"""Authentication helpers for Law Firm Manager.

Uses versioned PBKDF2-HMAC-SHA256 hashes and upgrades legacy unsalted SHA-256
hashes only after a successful login. This module deliberately has no Streamlit
or application-data dependencies so it can be tested independently.
"""

import hashlib
import hmac
import re
import secrets
import sqlite3

HASH_SCHEME = "pbkdf2_sha256"
PBKDF2_ITERATIONS = 600_000
SALT_BYTES = 16
HASH_BYTES = 32
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,64}$")


def validate_username(username):
    if not isinstance(username, str) or not USERNAME_RE.fullmatch(username):
        raise ValueError("Username must be 3–64 characters: letters, numbers, '.', '_' or '-'.")
    return username


def validate_password(password):
    if not isinstance(password, str) or len(password) < 12 or len(password) > 1024:
        raise ValueError("Choose a password of at least 12 characters (maximum 1024).")
    categories = sum((
        any(c.islower() for c in password),
        any(c.isupper() for c in password),
        any(c.isdigit() for c in password),
        any(not c.isalnum() for c in password),
    ))
    if categories < 3:
        raise ValueError("Use at least three of: lowercase, uppercase, numbers, and symbols.")
    return password


def _encode_password(password):
    salt = secrets.token_bytes(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt,
                                 PBKDF2_ITERATIONS, dklen=HASH_BYTES)
    return f"{HASH_SCHEME}${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def hash_password(password):
    validate_password(password)
    return _encode_password(password)


def _verify_pbkdf2(password, encoded):
    try:
        scheme, rounds_text, salt_hex, digest_hex = encoded.split("$", 3)
        rounds = int(rounds_text)
        if (scheme != HASH_SCHEME or not 100_000 <= rounds <= 2_000_000
                or not 32 <= len(salt_hex) <= 128 or len(digest_hex) != HASH_BYTES * 2):
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        if not 16 <= len(salt) <= 64 or len(expected) != HASH_BYTES:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt,
                                     rounds, dklen=len(expected))
        return hmac.compare_digest(actual, expected)
    except (AttributeError, TypeError, ValueError, UnicodeError):
        return False


def verify_password(password, encoded):
    """Return (valid, is_legacy_sha256); reject malformed encodings closed."""
    if not isinstance(password, str) or not isinstance(encoded, str):
        return False, False
    if encoded.startswith(HASH_SCHEME + "$"):
        return _verify_pbkdf2(password, encoded), False
    if re.fullmatch(r"[0-9a-fA-F]{64}", encoded):
        actual = hashlib.sha256(password.encode("utf-8")).hexdigest()
        return hmac.compare_digest(actual.lower(), encoded.lower()), True
    return False, False


def ensure_auth_schema(conn):
    """Add the one nullable-safe auth flag; leave all pre-existing rows intact."""
    columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
    if "must_change_password" not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN must_change_password INTEGER NOT NULL DEFAULT 0")


def user_count(conn):
    return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]


def get_session_user(conn, user_id):
    """Load authoritative session claims; never trust a role cached in UI state."""
    if user_id is None:
        return None
    return conn.execute(
        "SELECT id, username, role, must_change_password FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()


def refresh_session_claims(session, account):
    """Refresh cached identity/role or revoke an invalid account session."""
    if account is None or account["role"] not in ("admin", "staff"):
        session["authenticated"] = False
        session["user_id"] = None
        session["username"] = None
        session["role"] = "staff"
        session["password_change_required"] = False
        return False
    session["authenticated"] = True
    session["user_id"] = account["id"]
    session["username"] = account["username"]
    session["role"] = account["role"]
    session["password_change_required"] = bool(account["must_change_password"])
    return True


def set_settings_for_admin(conn, values, actor_user_id):
    """Atomically update settings only if actor remains an admin at commit time."""
    if not isinstance(values, dict) or not values:
        return False
    conn.execute("BEGIN IMMEDIATE")
    try:
        actor = conn.execute("SELECT role FROM users WHERE id = ?", (actor_user_id,)).fetchone()
        if actor is None or actor["role"] != "admin":
            conn.rollback()
            return False
        conn.executemany(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            [(key, value) for key, value in values.items()],
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise


def bootstrap_admin(conn, username, password):
    """Atomically create the sole initial admin; there is no later bootstrap path."""
    validate_username(username)
    validate_password(password)
    conn.execute("BEGIN IMMEDIATE")
    try:
        if user_count(conn) != 0:
            conn.rollback()
            return False
        conn.execute(
            "INSERT INTO users (username, password_hash, role, must_change_password) VALUES (?, ?, 'admin', 0)",
            (username, hash_password(password)),
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise


def authenticate_user(conn, username, password):
    """Authenticate and upgrade valid legacy hashes in place; return (id, role, force-change)."""
    if not isinstance(username, str) or not isinstance(password, str) or not username or not password:
        return None, None, False
    row = conn.execute(
        "SELECT id, username, password_hash, role, must_change_password FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    if row is None:
        return None, None, False
    valid, legacy = verify_password(password, row["password_hash"])
    if not valid:
        return None, None, False

    must_change = bool(row["must_change_password"])
    if legacy:
        # Legacy admin accounts are forced through a password change; the legacy
        # hash is still migrated now, and the required-change flag survives logout.
        must_change = must_change or row["username"] == "admin"
        upgraded = _encode_password(password)
        conn.execute("BEGIN IMMEDIATE")
        try:
            changed = conn.execute(
                "UPDATE users SET password_hash = ?, must_change_password = ? WHERE id = ? AND password_hash = ?",
                (upgraded, int(must_change), row["id"], row["password_hash"]),
            ).rowcount
            conn.commit()
            if changed != 1:
                # Another login/password change won the race; do not authenticate stale credentials.
                return None, None, False
        except Exception:
            conn.rollback()
            raise
    return row["id"], row["role"], must_change


def change_password(conn, user_id, new_password):
    validate_password(new_password)
    result = conn.execute(
        "UPDATE users SET password_hash = ?, must_change_password = 0 WHERE id = ?",
        (hash_password(new_password), user_id),
    )
    conn.commit()
    return result.rowcount == 1


def create_user(conn, username, password, role, actor_user_id):
    """Create a staff/admin account only when called for a current admin actor."""
    validate_username(username)
    validate_password(password)
    if role not in ("admin", "staff"):
        raise ValueError("Role must be admin or staff.")
    conn.execute("BEGIN IMMEDIATE")
    try:
        actor = conn.execute("SELECT role FROM users WHERE id = ?", (actor_user_id,)).fetchone()
        if actor is None or actor["role"] != "admin":
            conn.rollback()
            return False
        conn.execute(
            "INSERT INTO users (username, password_hash, role, must_change_password) VALUES (?, ?, ?, 0)",
            (username, hash_password(password), role),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        conn.rollback()
        return False
    except Exception:
        conn.rollback()
        raise


def delete_user(conn, user_id, actor_user_id):
    """Delete a different user's account only for an admin; retain the final admin."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        actor = conn.execute("SELECT role FROM users WHERE id = ?", (actor_user_id,)).fetchone()
        target = conn.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone()
        if (actor is None or actor["role"] != "admin" or target is None
                or user_id == actor_user_id):
            conn.rollback()
            return False
        if target["role"] == "admin":
            admins = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'").fetchone()[0]
            if admins <= 1:
                conn.rollback()
                return False
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise

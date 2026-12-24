import hashlib
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

import auth_security as auth

GOOD_PASSWORD = "ChangeMe-Strong-482!"


class AuthSecurityTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tempdir.name) / "fixture.sqlite3"
        self.conn = self.connect()

    def tearDown(self):
        self.conn.close()
        self.tempdir.cleanup()

    def connect(self):
        conn = sqlite3.connect(self.db_path, timeout=8)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'staff',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
        conn.execute("CREATE TABLE IF NOT EXISTS clients (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        auth.ensure_auth_schema(conn)
        conn.commit()
        return conn

    def add_legacy_user(self, username="legacy", password="Old-Password-123!	"):
        old_hash = hashlib.sha256(password.encode()).hexdigest()
        cur = self.conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, 'staff')",
            (username, old_hash),
        )
        self.conn.commit()
        return cur.lastrowid, old_hash

    def test_first_run_bootstrap_uses_strong_salted_hash_and_is_one_time(self):
        self.assertEqual(auth.user_count(self.conn), 0)
        self.assertTrue(auth.bootstrap_admin(self.conn, "eli_admin", GOOD_PASSWORD))
        self.assertFalse(auth.bootstrap_admin(self.conn, "replacement", "Different-Strong-492!"))
        row = self.conn.execute("SELECT username, password_hash, role FROM users").fetchone()
        self.assertEqual((row["username"], row["role"]), ("eli_admin", "admin"))
        self.assertTrue(row["password_hash"].startswith("pbkdf2_sha256$600000$"))
        self.assertNotEqual(row["password_hash"], GOOD_PASSWORD)
        self.assertTrue(auth.verify_password(GOOD_PASSWORD, row["password_hash"])[0])
        self.assertFalse(auth.verify_password("Wrong-Password-984!", row["password_hash"])[0])

    def test_bootstrap_rejects_weak_input_without_creating_an_account(self):
        for username, password in (("x", GOOD_PASSWORD), ("valid_user", "weak"),
                                   ("valid_user", "alllowercaseonly"),
                                   ("valid_user", "A" * 1025 + "1!")):
            with self.subTest(username=username, length=len(password)):
                with self.assertRaises(ValueError):
                    auth.bootstrap_admin(self.conn, username, password)
        self.assertEqual(auth.user_count(self.conn), 0)

    def test_legacy_login_migrates_hash_and_preserves_fixture_data(self):
        user_id, old_hash = self.add_legacy_user()
        self.conn.execute("INSERT INTO clients (id, name) VALUES (11, 'Fixture Client')")
        self.conn.commit()
        self.assertEqual(auth.authenticate_user(self.conn, "legacy", "Wrong-Password-984!"), (None, None, False))
        self.assertEqual(self.conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()[0], old_hash)
        self.assertEqual(auth.authenticate_user(self.conn, "legacy", "Old-Password-123!\t"), (user_id, "staff", False))
        upgraded = self.conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()[0]
        self.assertTrue(upgraded.startswith("pbkdf2_sha256$600000$"))
        self.assertNotEqual(upgraded, old_hash)
        self.assertEqual(auth.authenticate_user(self.conn, "legacy", "Old-Password-123!\t"), (user_id, "staff", False))
        self.assertEqual(self.conn.execute("SELECT name FROM clients WHERE id = 11").fetchone()[0], "Fixture Client")
        self.assertEqual(auth.user_count(self.conn), 1)

    def test_legacy_admin_login_migrates_then_forces_new_password(self):
        old_hash = hashlib.sha256("x".encode()).hexdigest()
        cur = self.conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES ('admin', ?, 'admin')", (old_hash,)
        )
        self.conn.commit()
        user_id = cur.lastrowid
        self.assertEqual(auth.authenticate_user(self.conn, "admin", "not-the-right-password"), (None, None, False))
        self.assertEqual(auth.authenticate_user(self.conn, "admin", "x"), (user_id, "admin", True))
        self.assertTrue(self.conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()[0].startswith("pbkdf2_sha256$"))
        self.assertEqual(self.conn.execute("SELECT must_change_password FROM users WHERE id = ?", (user_id,)).fetchone()[0], 1)
        self.assertTrue(auth.change_password(self.conn, user_id, GOOD_PASSWORD))
        self.assertEqual(self.conn.execute("SELECT must_change_password FROM users WHERE id = ?", (user_id,)).fetchone()[0], 0)
        self.assertEqual(auth.authenticate_user(self.conn, "admin", "x"), (None, None, False))
        self.assertEqual(auth.authenticate_user(self.conn, "admin", GOOD_PASSWORD), (user_id, "admin", False))

    def test_user_management_requires_admin_and_protects_final_admin(self):
        self.assertTrue(auth.bootstrap_admin(self.conn, "main_admin", GOOD_PASSWORD))
        admin_id = self.conn.execute("SELECT id FROM users WHERE username='main_admin'").fetchone()[0]
        self.assertFalse(auth.create_user(self.conn, "staff_one", GOOD_PASSWORD, "staff", None))
        self.assertFalse(auth.create_user(self.conn, "staff_one", GOOD_PASSWORD, "staff", 9999))
        self.assertTrue(auth.create_user(self.conn, "staff_one", GOOD_PASSWORD, "staff", admin_id))
        staff_id = self.conn.execute("SELECT id FROM users WHERE username='staff_one'").fetchone()[0]
        self.assertFalse(auth.delete_user(self.conn, admin_id, admin_id))
        self.assertFalse(auth.delete_user(self.conn, admin_id, staff_id))
        self.assertFalse(auth.delete_user(self.conn, admin_id, admin_id + 999))
        self.assertTrue(auth.delete_user(self.conn, staff_id, admin_id))
        self.assertEqual(auth.user_count(self.conn), 1)

    def test_session_claims_refresh_role_and_revoke_deleted_or_invalid_accounts(self):
        self.assertTrue(auth.bootstrap_admin(self.conn, "session_admin", GOOD_PASSWORD))
        row = auth.get_session_user(self.conn, 1)
        session = {"authenticated": True, "user_id": 1, "username": "stale",
                   "role": "staff", "password_change_required": True}
        self.assertTrue(auth.refresh_session_claims(session, row))
        self.assertEqual(session["role"], "admin")
        self.assertEqual(session["username"], "session_admin")
        self.assertFalse(session["password_change_required"])

        self.conn.execute("UPDATE users SET role='staff', must_change_password=1 WHERE id=1")
        self.conn.commit()
        changed = auth.get_session_user(self.conn, 1)
        self.assertTrue(auth.refresh_session_claims(session, changed))
        self.assertEqual(session["role"], "staff")
        self.assertTrue(session["password_change_required"])

        self.conn.execute("DELETE FROM users WHERE id=1")
        self.conn.commit()
        self.assertIsNone(auth.get_session_user(self.conn, 1))
        self.assertFalse(auth.refresh_session_claims(session, None))
        self.assertFalse(session["authenticated"])
        self.assertIsNone(session["user_id"])
        self.assertIsNone(session["username"])
        self.assertEqual(session["role"], "staff")
        self.assertFalse(session["password_change_required"])

    def test_session_claims_reject_unknown_database_role(self):
        session = {"authenticated": True, "user_id": 4, "username": "cached",
                   "role": "admin", "password_change_required": False}
        self.assertFalse(auth.refresh_session_claims(session, {
            "id": 4, "username": "bad_role", "role": "owner", "must_change_password": 0
        }))
        self.assertFalse(session["authenticated"])

    def test_settings_writes_are_admin_only_and_recheck_current_actor(self):
        self.assertTrue(auth.bootstrap_admin(self.conn, "settings_admin", GOOD_PASSWORD))
        admin_id = self.conn.execute("SELECT id FROM users WHERE username='settings_admin'").fetchone()[0]
        self.assertTrue(auth.create_user(self.conn, "settings_staff", GOOD_PASSWORD, "staff", admin_id))
        staff_id = self.conn.execute("SELECT id FROM users WHERE username='settings_staff'").fetchone()[0]
        self.assertFalse(auth.set_settings_for_admin(self.conn, {"firm_name": "No"}, staff_id))
        self.assertFalse(auth.set_settings_for_admin(self.conn, {"firm_name": "No"}, 99999))
        self.assertTrue(auth.set_settings_for_admin(self.conn,
            {"firm_name": "Authorized", "default_rate": "275"}, admin_id))
        self.assertEqual(self.conn.execute("SELECT value FROM settings WHERE key='firm_name'").fetchone()[0], "Authorized")
        self.conn.execute("UPDATE users SET role='staff' WHERE id=?", (admin_id,))
        self.conn.commit()
        self.assertFalse(auth.set_settings_for_admin(self.conn, {"firm_name": "Stale role"}, admin_id))
        self.conn.execute("DELETE FROM users WHERE id=?", (admin_id,))
        self.conn.commit()
        self.assertFalse(auth.set_settings_for_admin(self.conn, {"firm_name": "Deleted actor"}, admin_id))
        self.assertEqual(self.conn.execute("SELECT value FROM settings WHERE key='firm_name'").fetchone()[0], "Authorized")

    def test_malformed_hash_and_empty_inputs_fail_closed(self):
        cur = self.conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES ('bad_hash', 'not-a-valid-hash', 'staff')"
        )
        self.conn.commit()
        self.assertEqual(auth.authenticate_user(self.conn, "bad_hash", "anything"), (None, None, False))
        self.assertEqual(auth.authenticate_user(self.conn, "", "x"), (None, None, False))
        self.assertFalse(auth.verify_password("pw", "pbkdf2_sha256$999999999$00$00")[0])
        self.assertIsNotNone(cur.lastrowid)

    def test_empty_schema_migration_adds_flag_without_touching_users(self):
        original_id, original_hash = self.add_legacy_user()
        auth.ensure_auth_schema(self.conn)
        self.assertIn("must_change_password", {row[1] for row in self.conn.execute("PRAGMA table_info(users)")})
        row = self.conn.execute("SELECT id, password_hash, must_change_password FROM users WHERE id = ?", (original_id,)).fetchone()
        self.assertEqual(row["id"], original_id)
        self.assertEqual(row["password_hash"], original_hash)
        self.assertEqual(row["must_change_password"], 0)

    def test_concurrent_first_run_has_exactly_one_winner(self):
        barrier = threading.Barrier(2)
        outcomes = []
        errors = []

        def attempt(username):
            conn = self.connect()
            try:
                barrier.wait()
                outcomes.append(auth.bootstrap_admin(conn, username, GOOD_PASSWORD))
            except Exception as exc:
                errors.append(exc)
            finally:
                conn.close()

        threads = [threading.Thread(target=attempt, args=(f"admin_{i}",)) for i in (1, 2)]
        for thread in threads: thread.start()
        for thread in threads: thread.join(timeout=15)
        self.assertFalse(errors, errors)
        self.assertEqual(sorted(outcomes), [False, True])
        self.assertEqual(auth.user_count(self.conn), 1)


if __name__ == "__main__":
    unittest.main()

# Authentication and deployment security notes

## Initial setup and accounts

- On an empty database, the app presents a one-time initial-administrator form. It requires a username and a user-chosen password; no seeded account or password is created.
- Setup is protected by a SQLite `BEGIN IMMEDIATE` transaction and succeeds only while the `users` table is empty. Once an account exists, that screen is unavailable. There is no public signup route; an authenticated administrator adds later accounts.
- Usernames are 3–64 ASCII letters, numbers, periods, underscores, or hyphens. Passwords must be 12–1024 characters and contain at least three of lowercase, uppercase, digits, and symbols.
- Passwords are salted and stored as versioned PBKDF2-HMAC-SHA256 values (600,000 iterations, 16-byte random salt). Verification uses constant-time comparison.
- Existing unsalted SHA-256 account hashes are retained until a correct login, then upgraded in place. The historical built-in admin credential, if still present in an older database, is recognized only to force a password change before the app can be used. Other existing accounts and client/case data are not reset or deleted.
- A `must_change_password` field is added to the `users` table where missing. This is an additive schema change; it does not rewrite application records.
- Account creation and deletion helpers require a current admin actor. The final administrator cannot be deleted. If a non-empty legacy database has no usable administrator, setup fails closed; recovery must be performed by an authorized operator using a separately reviewed, offline procedure. No recovery backdoor is included.
- Each Streamlit rerun reloads the authenticated user's ID, username, role, and forced-password-change flag from SQLite. A missing account or invalid role clears the session; role changes take effect on the next rerun. If validation fails, the session is revoked rather than trusted.
- Settings UI is admin-only and settings updates independently check the actor's current database role inside an immediate write transaction. Other business-data writes remain behind the existing admin-only UI checks; account-management helpers also validate admin authority against the database.

## Deployment limitations and caveats

This application-level login is not a complete production security boundary. The app does not provide login throttling, MFA, account recovery, or a general self-service password-change screen. Anyone able to read or replace the SQLite file or application files can compromise the system. The database contains sensitive legal/client records and should be kept on access-controlled storage with encrypted backups; use an authenticated, TLS-protected deployment and restrict network access. Review Streamlit deployment settings, file-upload storage, logging, and retention before handling real matters. Do not expose this app directly to the public internet without a separately reviewed perimeter and operational controls.

The repository's earlier revisions may still contain the former default credential in Git history; changing this working tree does not rewrite history or patch an already-running deployment. Upgrade the deployed code through a reviewed release, restrict access, and ensure any existing default account completes the forced password change. No remote repository or production database was changed as part of this security work.

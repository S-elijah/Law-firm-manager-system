# Law Firm Manager

A Streamlit and SQLite case-management prototype for small law firms. It brings client, case, hearing, document, time-entry, billing, invoice, calendar, search, reporting, and user-management workflows into one application.

> **Status: prototype, not production-ready.** The app can hold sensitive legal and client records. Read [SECURITY.md](SECURITY.md) before running or deploying it, and use synthetic records for evaluation.

## Goals

- Keep case-related records and hearing dates organized in one local application.
- Give administrators tools to manage records, users, and firm settings, while staff accounts are view-only in the UI.
- Turn recorded billable time into PDF invoices and provide basic reporting.

## Architecture and how it works

- **Application/UI:** `app.py` implements the Streamlit interface and workflows.
- **Authentication:** `auth_security.py` provides password hashing, login/session checks, first-admin setup, and account-management helpers. Passwords use salted PBKDF2-HMAC-SHA256; legacy SHA-256 hashes are upgraded after a successful login.
- **Data:** SQLite stores clients, cases, hearings, document metadata, time entries, invoices, users, and settings. The app creates its database tables as needed. Uploaded files and generated invoice PDFs are stored in local `documents/` and `invoices/` directories.
- **Presentation/output:** pandas, Matplotlib and Plotly support tables/charts; `streamlit-calendar` supplies the hearing calendar; ReportLab generates invoice PDFs.

### Main features

| Area | What the code provides |
|---|---|
| Dashboard and reports | Summary metrics, recent cases, case-status and billing views, and upcoming-hearing information |
| Clients and cases | Search and manage client and case records, including case details and status |
| Hearings and calendar | Add and view hearing records, filter upcoming dates, and use a calendar view |
| Documents | Upload, view/download, and delete case-related files |
| Time, billing, and invoices | Record billable time and rates, review totals, and generate PDF invoices from time entries |
| Search | Search across the application's client, case, hearing, and document information |
| Accounts and settings | One-time initial administrator setup; admins manage accounts and firm settings; staff access is read-only in the UI |

## Run locally

Use a supported Python installation (the repository does not pin a Python version). From the repository root:

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux:       source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

On a fresh database, create the first administrator with a password you choose, then sign in. There is no seeded login or public signup; an administrator creates later accounts.

## Tests

Run the available authentication/security unit tests from the repository root:

```bash
python -m unittest -v test_auth_security.py
```

These tests exercise authentication helpers and related database/session behavior. They are not a full Streamlit UI, integration, deployment, or security audit.

## Screenshots

No application screenshots are currently included in this repository. If adding one, use a local demo with synthetic data and remove client names, matter details, credentials, and other identifying information.

## Security, privacy, and limitations

This is not a complete production security boundary. Application login does not provide login throttling, MFA, account recovery, or a general self-service password-change flow. Anyone able to read or replace the SQLite database or application files may compromise the system. Uploaded documents, logs, backups, deployment configuration, and retention also need separate review. Do not expose the app directly to the public internet; a real deployment needs access-controlled storage, encrypted backups, TLS, network restrictions, and independently reviewed operational controls. See [SECURITY.md](SECURITY.md) for details and migration caveats.

Use synthetic data for development. Do not place real legal/client records in a public or unreviewed deployment. Existing application data is not reset by the authentication migration; older repository history may also contain outdated material, so updating this README or working tree does not sanitize history or an already-running deployment.

## Project value and possible next steps

The project demonstrates a multi-page business app built with Streamlit, relational data modeling with SQLite, role-aware workflows, password-hash migration, calendar/reporting views, and PDF generation. Useful next steps would be integration tests for the UI and data workflows, a documented and tested backup/restore and retention process, and a separately reviewed production deployment/security design.

## Repository layout

```text
app.py                 Streamlit application and workflows
auth_security.py       Authentication and account-security helpers
test_auth_security.py  Authentication/security unit tests
requirements.txt       Python dependencies
SECURITY.md            Authentication and deployment caveats
```

Runtime data directories and the SQLite database are created locally by the application as needed; do not commit real records or generated sensitive files.

## Credits and license

The repository credits **Elijah Senabulya** and **Judiya Tumusiime**. License: [MIT](LICENSE).

- Email: [senabulyaelijahk@gmail.com](mailto:senabulyaelijahk@gmail.com), [tumsiimejdaia@gmail.com](mailto:tumsiimejdaia@gmail.com)
- LinkedIn: [Elijah Senabulya](https://www.linkedin.com/in/elijah-senabulya-72ba35324)
- X: [@KSenabulyaE](https://x.com/KSenabulyaE)
- GitHub: [S-elijah](https://github.com/S-elijah), [tumsiimejdala-rgb](https://github.com/tumsiimejdala-rgb)

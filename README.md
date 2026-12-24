<h1 align="center"> Law Firm Manager</h1>
<h3 align="center">Complete Case Management System for Small Law Firms</h3>

<p align="center">
  <img src="https://readme-typing-svg.herokuapp.com?font=Fira+Code&size=22&pause=1000&color=FFD700&background=0A1F44&center=true&vCenter=true&width=600&lines=Manage+Clients+%26+Cases;Track+Hearings+%26+Documents;Generate+Invoices;Time+%26+Billing+Tracking" alt="Typing SVG" />
</p>

<p align="center">
  <!-- Languages & Frameworks -->
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" />
  <img src="https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white" />
  <img src="https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white" />
  <img src="https://img.shields.io/badge/Matplotlib-11557C?style=for-the-badge&logo=matplotlib&logoColor=white" />
  <img src="https://img.shields.io/badge/ReportLab-1A1A1A?style=for-the-badge&logo=python&logoColor=white" />
  <br />
  <!-- Tools & Deployment -->
  <img src="https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white" />
  <img src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white" />
  <img src="https://img.shields.io/badge/Streamlit_Cloud-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge&logo=opensourceinitiative&logoColor=white" />
</p>

---

###  Project Overview
**Law Firm Manager** is a complete, web‑based case management system designed for small law firms. It helps legal professionals manage clients, cases, hearings, documents, time tracking, billing, and invoices – all in one place.

---

###  Key Features

| Feature | Description |
|---------|-------------|
| **Dashboard** | Key metrics (clients, cases, upcoming hearings) and recent activity |
| **Client Management** | Add, edit, delete, and search clients |
| **Case Management** | Full CRUD with case type, court, judge, opposing counsel, filing date, status |
| **Hearings** | Add, edit, delete; filter upcoming; interactive calendar view |
| **Document Management** | Upload, download, and delete case‑related files |
| **Time & Billing** | Log hours per case with custom rate; view billable totals |
| **Invoice Generation** | Create PDF invoices from billable time entries; track payments |
| **Calendar View** | Interactive month/week/day view of all hearings |
| **Global Search** | One search box across clients, cases, hearings, and documents |
| **User Roles** | `Admin` (full CRUD) and `Staff` (view‑only) with separate logins |
| **Reports** | Case status distribution, upcoming hearings, top clients, billing summary |
| **Settings** | Configure firm name and default hourly rate |

---

###  Technology Stack

| Area | Technology |
|------|------------|
| **Frontend / UI** | [Streamlit](https://streamlit.io/) |
| **Database** | SQLite |
| **Charts** | Matplotlib, Plotly |
| **Calendar** | [streamlit-calendar](https://github.com/imxiaoyu/streamlit-calendar) |
| **PDF Generation** | ReportLab |
|| **Authentication** | PBKDF2-HMAC-SHA256 password hashing (Python standard library) |
| **Version Control** | Git / GitHub |
| **Deployment** | [Streamlit Cloud](https://streamlit.io/cloud) |

---

### Authentication and Security

On first launch with an empty database, create the administrator using a password you choose. There is no seeded login or public signup after setup; an authenticated administrator creates later accounts. Existing accounts and case data are retained. Legacy SHA-256 password hashes are upgraded after a successful login; the historical built-in admin credential, if still present, requires an immediate password change. New passwords must be at least 12 characters with at least three character categories.

See [SECURITY.md](SECURITY.md) for the migration details, setup caveats, and deployment security limitations. This app stores sensitive legal records; application login alone is not an internet-facing production security boundary.

---

###  Connect with Us

<div align="left">

| Platform | Contact |
|----------|---------|
|  **Email** | [senabulyaelijahk@gmail.com](mailto:senabulyaelijahk@gmail.com) & [tumsiimejdaia@gmail.com](mailto:tumsiimejdaia@gmail.com)|
|  **LinkedIn** | [Elijah Senabulya](https://www.linkedin.com/in/elijah-senabulya-72ba35324) |
|  **X (Twitter)** | [@KSenabulyaE](https://x.com/KSenabulyaE) |
|  **GitHub** | [S-elijah](https://github.com/S-elijah) & [tumsiimejdala-rgb]( https://github/.com/tumsiimejdala-rgb)| 

</div>

---


###  Project Structure

```
Law-firm-manager/
├── app.py                # Main application
├── requirements.txt      # Python dependencies
├── .gitignore            # Ignored files/folders
├── README.md             # This file
├── law_firm.db           # SQLite database (auto‑created)
├── documents/            # Uploaded case documents
└── invoices/             # Generated PDF invoices
```

---

###  Example Use Cases

- **Case Management** – Track all case details, status, and key personnel.
- **Hearing Scheduling** – Never miss a hearing with calendar and upcoming filters.
- **Document Storage** – Keep all case‑related files organised and accessible.
- **Time Tracking** – Log hours accurately for billing purposes.
- **Invoice Generation** – Create professional invoices from billable time.
- **Reporting** – Get insights into case distribution and financial performance.

---

###  Contributing

Contributions are welcome! Here's how you can help:

1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/AmazingFeature`).
3. Commit your changes (`git commit -m 'Add some amazing feature'`).
4. Push to the branch (`git push origin feature/AmazingFeature`).
5. Open a Pull Request.

---

###  License

This project is licensed under the **MIT License** – see the [LICENSE](LICENSE) file for details.

documents, time tracking, billing, and invoices – all in one place.

---


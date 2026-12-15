# TraceX phase guide

These launchers use the current source. You do not need to run them in order. Use `.\Phase-18-Testing-and-Hardening.ps1` from the project root. Add `-CheckOnly` for local tests and packaging without deployment.

| Phase | Script or guide | Purpose |
|---|---|---|
| 00 | [Tool Setup](Phase-00-Tool-Setup.ps1) | Install dependencies and check Docker and PostgreSQL. |
| 01 | [App Startup](Phase-01-App-Startup.ps1) | Build the dashboard and start the local API. |
| 02 | [Evidence Storage](Phase-02-Evidence-Storage.ps1) | Apply migrations and verify evidence storage. |
| 03 | [Log Import](Phase-03-Log-Import.ps1) | Check multi-source log imports and rejected records. |
| 04 | [Event Correlation](Phase-04-Event-Correlation.ps1) | Link events and calculate incident risk. |
| 05 | [MITRE Mapping](Phase-05-MITRE-Mapping.ps1) | Check ATT&CK technique suggestions and reviews. |
| 06 | [Interactive Timeline](Phase-06-Interactive-Timeline.ps1) | Build the dashboard with the event timeline. |
| 07 | [Wazuh Alerts](Phase-07-Wazuh-Alerts.ps1) | Verify imported Wazuh alerts. |
| 08 | [Incident Summary](Phase-08-Incident-Summary.ps1) | Check incident summaries and response recommendations. |
| 09 | [PDF Reports](Phase-09-PDF-Reports.ps1) | Check investigation report generation. |
| 10 | [Login and Backups](Phase-10-Login-and-Backups.ps1) | Check access, verify backup recovery and launch the local app. |
| 11 | [Live Wazuh](Phase-11-Live-Wazuh.ps1) | Connect the live Wazuh reader and start TraceX. |
| 12 | [Local AI](Phase-12-Local-AI.ps1) | Configure or check local AI incident analysis. |
| 12.1 | [AI Copilot](Phase-12.1-AI-Copilot.ps1) | Check interactive analyst chat and launch the AI workflow. |
| 13 | [Docker Deployment](Phase-13-Docker-Deployment.ps1) | Build, deploy or verify Docker services. |
| 14 | [SOC Dashboard](Phase-14-SOC-Dashboard.ps1) | Check sign-in, dashboard charts and sign-out. |
| 15 | [Case Management](Phase-15-Case-Management.ps1) | Verify case access and the incident queue. |
| 16 | [User IP Investigation](Phase-16-User-IP-Investigation.ps1) | Verify user and IP searches and activity profiles. |
| 17 | [Roles and Audit](Phase-17-Roles-and-Audit.ps1) | Check role access, notifications and audit history. |
| 18 | [Testing and Hardening](Phase-18-Testing-and-Hardening.ps1) | Check dependencies, package source and verify security headers. |
| 19 | [Documentation and interview prep](Phase-19-Documentation.md) | Review architecture, sample demo and interview answers. |

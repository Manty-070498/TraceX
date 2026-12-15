# TraceX | SOC investigation workspace

TraceX reconstructs security incidents from Windows, PowerShell, network and Wazuh events. Analysts can trace events to evidence, review ATT&CK mappings, track cases and export PDF reports. The dashboard runs on http://127.0.0.1:8001/.

[![TraceX checks](https://github.com/Manty-070498/TraceX/actions/workflows/checks.yml/badge.svg)](https://github.com/Manty-070498/TraceX/actions/workflows/checks.yml) · [Security checks](#security-checks) · [Browse phases 00 to 19 by name and purpose](Phase-Guide.md)

## Inside TraceX

### SOC overview

The lab dashboard shows 101 events, including 95 Wazuh alerts, and one open critical incident.

![SOC overview in the TraceX lab](docs/screenshots/soc-overview.png)

### Attack timeline

Six events across Windows, PowerShell and network logs show what happened on LAB-01 over 12 minutes. Select an event to inspect its source record.

![Attack timeline in the TraceX lab](docs/screenshots/attack-timeline.png)

<details>
<summary>Security events</summary>

Check the Wazuh reader heartbeat, import evidence and review rejected records before investigating.

![Security events in the TraceX lab](docs/screenshots/security-events.png)

</details>

<details>
<summary>User and IP investigation</summary>

Compare login outcomes and risk by account. Select a user to follow related IP addresses.

![User and IP investigation in the TraceX lab](docs/screenshots/user-investigation.png)

</details>

<details>
<summary>Case management</summary>

Assign an owner, set priority and attach stored evidence to the unusual login case.

![Case management in the TraceX lab](docs/screenshots/case-management.png)

</details>

<details>
<summary>Notifications</summary>

Open the incident behind a notification and track which updates you have read.

![Notifications in the TraceX lab](docs/screenshots/notifications.png)

</details>

<details>
<summary>TraceX Copilot</summary>

Ask a general security question or review an incident. The mode selector shows when Groq is used. Saved chats can be deleted individually from local history.

![TraceX Copilot with an empty chat history](docs/screenshots/copilot.png)

</details>

<details>
<summary>Access and audit</summary>

Administrators can manage the viewer and responder accounts and review recorded actions.

![Access and audit in the TraceX lab](docs/screenshots/access-audit.png)

</details>

<details>
<summary>System health</summary>

Check the API and PostgreSQL connection separately from the Wazuh feed.

![System health in the TraceX lab](docs/screenshots/system-health.png)

</details>

## Try the sample investigation

Use a fresh Windows lab with Python 3.14, Node.js 24, npm, PowerShell and Docker Desktop running Linux containers. Keep the original credentials if the tracex_data volume already exists. A fresh installation should use a separate lab with no existing TraceX volume.

Run these commands in the project directory. The native launcher runs the current code with PostgreSQL in Docker and does not require a cloud key or a Wazuh manager.

    .\setup.ps1
    .\Phase-10-Login-and-Backups.ps1

Leave the terminal open. In another PowerShell window in the same directory, copy the generated administrator password.

    Get-Content -Raw .tracex-key | Set-Clipboard

Sign in as analyst. Clear the clipboard after use. Import Windows.csv, PowerShell.json and Network.csv from samples using their matching sources in Security events. The samples include a timestamp with no timezone to demonstrate rejection. Open Investigate and select alex. Review both associated IPs, the incident timeline and the evidence before creating a case. The data is simulated. Risk scores are investigation aids.

## Existing full Docker deployment

For a configured local Wazuh manager and Groq integration, see Phase-13-Docker-Deployment.md for prerequisites. Use the existing project directory and secrets. Run the following command to rebuild and verify the complete application.

    .\Phase-18-Testing-and-Hardening.ps1

The command checks dependencies and release contents, runs tests, applies database migrations, verifies a backup and checks the running services. Use -CheckOnly for local tests and packaging without deployment, or -VerifyOnly to check an existing deployment. Do not start the native and containerized app together.

## Access and privacy

The analyst account administers the workspace. Access & audit can enable viewer for investigation and report access or responder for additional case management. Notifications track high-risk activity and case changes. See SECURITY.md before handling real data.

## Implementation

React, D3 and Tailwind provide the interface. FastAPI serves the dashboard and API. PostgreSQL stores source records, evidence, correlations, cases and audit entries. Alembic manages schema changes. Tests use synthetic data and SQLite. The live verification scripts separately check PostgreSQL and Docker services.

## Security checks

Each push and pull request runs a release-file check and a dedicated security test step in [GitHub Actions](https://github.com/Manty-070498/TraceX/actions/workflows/checks.yml). The badge above reflects the full workflow.

| Area | What the checks cover |
| --- | --- |
| Authentication | Sign-in cooldown, session replacement, logout and browser origin checks |
| Authorization | Viewer and responder permissions, restricted administrator actions and disabled accounts |
| Copilot privacy | Credential filtering, mocked cloud requests and deletion of individual conversations |
| Deployment | Read-only Wazuh log mounts, file-based secrets and Compose configuration |
| Release contents | Approved file list, excluded paths and selected credential patterns |

### Security review snapshot

- **Local tests** — 56 Python and 7 JavaScript tests passed across the application.
- **Dependency review** — OSV returned no matching advisories for 36 PyPI and 116 npm package versions at scan time.
- **Isolated Docker candidate** — 11 configuration checks and 9 selected tests passed. The candidate used a non-root process, a read-only root filesystem, dropped capabilities and loopback-only networking.

The Docker run covered an earlier candidate, before the logout and chat deletion changes. The OSV and Docker results are historical checks outside the CI workflow. [See commands, scope and limitations](SECURITY.md#running-the-security-checks).

## Release checks

GitHub Actions runs the test suites, production build and source packaging on pushes and pull requests. The release manifest is tools/release-files.txt. Add new source paths deliberately. The release command writes a ZIP and SHA-256 checksum under release. Review changes and sample data before publication.


## Investigation and interview guide

[Open the Phase 19 guide](docs/TraceX-Guide.md) for the architecture diagram, worked timeline, five-minute demo and interview practice.

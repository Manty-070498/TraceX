# TraceX | Investigation and interview guide

Phase 19 · Windows lab · Sample account alex on LAB-01

## TraceX | From logs to a case

TraceX helps a SOC analyst reconstruct activity across several log sources, inspect the evidence behind each decision and document a response. The worked example uses simulated events.

### The investigation question

Did a successful sign-in on LAB-01 lead to an unauthorized privilege change or data transfer? Start with the observed events, establish a timeline and record what still needs confirmation.

### What the analyst can do

Search a user or IP, filter login outcomes, inspect related devices and expand events to find evidence IDs and row numbers. The incident view adds risk, suggested ATT&CK techniques and a PDF export. Cases preserve notes, assignments and status changes.

### What runs locally

React, Tailwind CSS and D3 provide the dashboard. FastAPI handles authentication and API requests. Python and Pandas normalize timestamps. SQLAlchemy connects to PostgreSQL 16. Alembic manages migrations. Docker Compose runs the full local deployment.

### Permissions and scope

The analyst account administers the workspace. Viewer can investigate, export reports and manage personal notifications. Responder also updates cases. Optional accounts start disabled. A case owner is a text label. The authenticated account is recorded separately.

### Where to look in the code

Start in backend/ingest.py and backend/correlation.py for detection. Follow backend/investigate.py for profile queries and frontend/Investigate.jsx for navigation. Review backend/access.py and backend/security.py for authorization and audit events.

**Scope for a portfolio demo**

Use synthetic records and keep the service on 127.0.0.1:8001. This is a single-workstation lab. It has no independent identity provider, immutable audit store or automated containment.

## Architecture and data flow

The dashboard and Wazuh reader use the same local database. Only the reader mounts the Wazuh log volume. The browser reaches TraceX through FastAPI.

~~~mermaid
flowchart TD
  UI[Analyst browser] --> API[FastAPI]
  W[Wazuh manager] -->|Read-only log volume| R[Reader]
  API --> P[Shared ingestion and correlation]
  R --> P
  P --> DB[(PostgreSQL)]
  DB -->|Investigation queries| API
  API -->|Dashboard and PDF| UI
  API -. Optional cloud chat .-> G[Groq]
~~~

### Evidence and event time

Manual uploads are limited to 2 MiB and 5,000 rows. Standard sources accept CSV or JSON arrays. Wazuh also supports JSONL. TraceX stores evidence and SHA-256 digests, handles repeated imports and records rejection reasons. Overview uses receipt time. Investigation uses source time in UTC.

### Optional cloud boundary

Cloud chat sends a question and recent context to Groq. SOC context uses selected categories and counts. Keep secrets and raw evidence out of prompts. A cloud answer is a suggestion that requires analyst review.

**Reading the arrows**

The diagram follows ingestion. The API also reads stored records to serve investigations and reports. Neither a browser nor the cloud model needs direct database access.

## Why the score reaches 100

The sample follows alex on LAB-01. The Windows log uses IST and the other records use UTC. After normalization, all six events fit inside a 12-minute span.

| UTC | IST | Activity | Points |
|---|---|---|---:|
| 04:30:00 | 10:00:00 | First failed login | 0 |
| 04:30:09 | 10:00:09 | Second failed login | 15 |
| 04:33:00 | 10:03:00 | Unusual successful login | 20 |
| 04:35:00 | 10:05:00 | Suspicious PowerShell activity | 20 |
| 04:38:00 | 10:08:00 | Administrator group change | 25 |
| 04:42:00 | 10:12:00 | Unusual outbound transfer | 20 |

### Correlation rule

TraceX groups matching records by host, account, Wazuh manager and agent. A successful login anchors the sequence. Two qualifying prior failures count once. Later signals must fit the window from the first linked event, normally 15 minutes. The next login ends the sequence. A lone success is insufficient.

### What the IPs establish

192.0.2.10 appears on four Windows events. 198.51.100.8 appears on the outbound transfer. The PowerShell row has no IP. A generic IP field does not establish direction, ownership or who initiated a connection.

### Review the ATT&CK suggestions

TraceX suggests T1078 (Valid Accounts) and T1059.001 (PowerShell) for this sample. Check sign-in details and script records. The transfer record alone cannot establish a command-and-control channel.

**Critical is a review priority**

The incident scores 100/100. Thresholds are 40 for Medium, 60 for High and 80 for Critical. A profile takes the maximum of linked incident risk, mapped Wazuh severity and a failure signal capped at 60. These scores are not probabilities.

## Run a SOC investigation

Use the existing deployment at http://127.0.0.1:8001/ with the analyst account. Keep credentials and any real logs off screen. If alex is already present, start with that profile.

### 00:00   |   Confirm system health

Open System health and Overview. Explain the difference between a working API, a reachable database and a connected reader. Point to the selected time range. Live Wazuh counts can vary during the demo.

### 00:40   |   Show the import trail

In a fresh lab, import samples/Windows.csv, samples/PowerShell.json and samples/Network.csv under the matching sources in Security events. Expect six accepted events and one rejected row with a missing timezone. On a repeated import, check for replay handling.

### 01:30   |   Investigate alex

Open Investigate, search alex and filter failed and successful logins. Show two failures and one success. Open each related IP and return through the related user. Expand a timeline entry to show its source, evidence ID and row number.

### 02:35   |   Explain the incident

Open Incidents and locate the LAB-01 login by title. Walk through the score on page 3. Show the technique suggestions, then export the incident PDF. The incident ID depends on the database.

### 03:30   |   Document the decision

In Cases, select the incident. In a disposable demo, assign an owner, choose Investigating, attach stored evidence and save the note below. Show the revision and notification. Resolve only after validation and add a separate closure note. In a shared lab, leave the form unsaved.

**Example case note**

Two failures preceded a successful login. A group change and outbound transfer followed. Confirm the sign-in with the account owner, check the approved change record and verify transfer direction and volume. Escalate if unauthorized.

## Explain the design in an interview

Use the opening answer as a starting point. Show one event and its original evidence, then explain a design decision and a limitation in your own words.

### How would you introduce TraceX?

I built TraceX to help an analyst connect events across multiple sources. In my lab, I can trace a login to a privilege change and a transfer, show the evidence behind the score, and document the investigation in a case. I use a simulated incident so the demo is reproducible.

### Why did you choose PostgreSQL?

Events, evidence and cases have relationships that I need to query and preserve. Foreign keys keep references consistent. Transactions let me save a case revision and its incident status together. Version checks reject conflicting edits.

### How do you handle false positives?

Two typing mistakes can precede a legitimate login. I check session context, change approvals, process logs and transfer records before escalation. Matching conditions determine priority. The analyst records the conclusion.

### How do you protect evidence?

I preserve source bytes and a SHA-256 digest. TraceX checks the digest when attaching evidence and during restore verification. A digest can expose a mismatch but cannot authenticate the collector or stop a privileged person from replacing both values.

### What bug did you solve?

Switching from a user to an IP briefly rendered the old response against a different profile layout. I tied each response to its request, cancelled obsolete fetches and added regression tests for both navigation directions.

### How did you test it and what comes next?

The Phase 18 run passed 53 Python and 7 JavaScript tests. I also checked the live API and validated backup restoration. I would next measure ingestion at scale and add individual identities, centralized audit storage and retention controls.

**Portfolio bullet**

Built a local SOC investigation platform with FastAPI, React, PostgreSQL and Wazuh. Correlated six simulated events across three sources in a 12-minute incident and linked the timeline to evidence, case history and PDF reports.


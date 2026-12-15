# TraceX | Phase 13 Docker deployment

Run commands in the existing TraceX folder on Windows. No new database password is needed. Keep the original .env and .tracex-key local. Do not replace them with files from a download. Existing PostgreSQL data stays in tracex_data.

## First switch from the native app

1. Start Docker Desktop in Linux container mode and confirm that the existing Wazuh manager is running. Keep the Phase 12.1 server running while preparing. In a second PowerShell terminal run:

       .\Phase-13-Docker-Deployment.ps1 -Prepare

   This discovers the manager and checks for a named volume mounted at /var/ossec/logs. It builds the local app image, reuses the database, applies migrations, takes a verified backup and starts disposable checks without publishing another port. It needs internet access for first-time package downloads. If preparation fails, leave the previous dashboard running and check the first error. If there are multiple Wazuh managers add -Manager followed by the container name.

2. After preparation passes, use Ctrl+C in the original native TraceX terminal. Wait for the dashboard and host reader to exit. Keep Docker Desktop and Wazuh running. Then run:

       .\Phase-13-Docker-Deployment.ps1 -Start

3. Sign in at http://127.0.0.1:8001/ with the same analyst credentials. Open Security events and check the heartbeat. Refresh the Incidents page and export a PDF. The terminal can close after the startup command completes.

4. To repeat the checks and send one synthetic test message to GPT-OSS 20B on Groq, run:

       .\Phase-13-Docker-Deployment.ps1 -VerifyOnly

   This uses API quota. No incident data or conversation history is sent by this check. A configured API key alone does not verify connectivity. A reader heartbeat verifies file access, not the arrival of new alerts. Check that the stored count increases when the manager emits a new alert.

## Later deployments

Use .\Phase-13-Docker-Deployment.ps1 to build and deploy in one command when the native server is stopped. Repeat -Prepare and -Start when changing code. The app and reader share the tracex-local:phase13 image. The app serves FastAPI and the React build. PostgreSQL and the new services use unless-stopped restart policies. Docker Desktop must be running. The separate Wazuh stack must still produce logs.

The reader only reads the external manager logs volume, with the file group ID added at startup. It never receives Docker socket access, the Groq key or the dashboard key. It does have database write access. A mounted log file may remain readable if the manager stops. Check the manager separately if alerts stop arriving. The reader starts at the end of the file. Review missing intervals and import exports if necessary.

The dashboard uses the host key as a Compose secret and Groq uses a file-backed Compose secret. The launcher creates .tracex-groq from the key in your environment or .env. Keep this private file in place for container restarts and never share it. Secrets are excluded from the build. Do not publish Compose config dumps, .env, .tracex-key, database backups, reports or chat history. The local Ollama instance is not exposed to containers. Local evidence lookup and rule-based summaries remain available. The database account is the existing lab account. Keep the service on loopback.

## Stop or roll back

    .\Phase-13-Docker-Deployment.ps1 -Stop
    .\Phase-12.1-AI-Copilot.ps1

This stops only TraceX reader and app containers. PostgreSQL and Wazuh stay running. Do not run docker compose down -v. If the log volume or its group permissions are incompatible, use native mode until the mount is reviewed. Do not grant privileged access to the reader.

## Clean machine

Use setup.ps1 to install the host dependencies. For a genuinely new database run Phase-00-Tool-Setup.ps1 first, configure your private Groq API key in .env, then run Phase-13-Docker-Deployment.ps1 with an existing running Wazuh manager. Never generate a replacement .env against an existing database. The package contains no private records.

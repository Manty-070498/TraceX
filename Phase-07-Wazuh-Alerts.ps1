# Phase 07 | Wazuh Alerts
# Verify imported Wazuh alerts.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = '.\.venv\Scripts\python.exe'
docker compose up -d --wait db
if ($LASTEXITCODE) { throw 'Check Docker Desktop' }
node --test tests/timeline.test.js
if ($LASTEXITCODE) { throw "Timeline tests failed" }
& $python -m pytest -q
if ($LASTEXITCODE) { throw 'Tests failed' }
& .\node_modules\.bin\vite.cmd build frontend
if ($LASTEXITCODE) { throw 'Dashboard build failed' }
& $python -m alembic upgrade head
if ($LASTEXITCODE) { throw 'Migration failed' }
& $python -m backend.check_phase07
if ($LASTEXITCODE) { throw "Wazuh check failed" }
& $python -m backend.serve






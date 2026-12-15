# Phase 11 | Live Wazuh
# Connect the live Wazuh reader and start TraceX.
param([string]$Manager = '', [switch]$VerifyOnly)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$python='.\.venv\Scripts\python.exe'
function Confirm-TraceXStep([string]$name) {
    if ($LASTEXITCODE -ne 0) { throw "TraceX stopped during $name." }
}
if ($VerifyOnly) {
    & $python -m backend.check_phase11 --live
    Confirm-TraceXStep 'live reader verification'
    return
}
& $python -c 'from backend.serve import reserve; reserve().close()'
Confirm-TraceXStep 'port check'
& $python -m backend.access
Confirm-TraceXStep 'access setup'
docker compose up -d --wait db
Confirm-TraceXStep 'PostgreSQL startup'
& $python -m alembic upgrade head
Confirm-TraceXStep 'schema migration'
& $python -m backend.recovery
Confirm-TraceXStep 'backup and restore'
& .\node_modules\.bin\vite.cmd build frontend
Confirm-TraceXStep 'frontend build'
& $python -m backend.check_phase11
Confirm-TraceXStep 'status check'
if ($Manager) {
    & $python -m backend.phase11 --manager $Manager
} else {
    & $python -m backend.phase11
}
Confirm-TraceXStep 'Phase 11'

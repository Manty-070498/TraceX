# Phase 10 | Login and Backups
# Check access, verify backup recovery and launch the local app.
param([switch]$Container,[switch]$VerifyOnly)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = '.\.venv\Scripts\python.exe'
function Confirm-TraceXStep([string]$name) {
    if ($LASTEXITCODE -ne 0) { throw "TraceX stopped during $name." }
}
if ($VerifyOnly) {
    & $python -m backend.check_phase10 --live
    Confirm-TraceXStep 'HTTP verification'
    return
}
& $python -c 'from backend.serve import reserve; reserve().close()'
Confirm-TraceXStep 'port check'
& $python -m backend.access
Confirm-TraceXStep 'access setup'
docker compose -f compose.yaml -f compose.app.yaml config --quiet
Confirm-TraceXStep 'compose validation'
docker compose up -d --wait db
Confirm-TraceXStep 'database startup'
& $python -m pytest -q
Confirm-TraceXStep 'Python tests'
node --test tests/timeline.test.js
Confirm-TraceXStep 'timeline tests'
& .\node_modules\.bin\vite.cmd build frontend
Confirm-TraceXStep 'frontend build'
& $python -m alembic upgrade head
Confirm-TraceXStep 'schema setup'
& $python -m backend.recovery
Confirm-TraceXStep 'backup and restore check'
& $python -m backend.check_phase10
Confirm-TraceXStep 'integrated tests'
if ($Container) {
    docker compose -f compose.yaml -f compose.app.yaml up -d --build --wait app
    Confirm-TraceXStep 'container startup'
    & $python -m backend.check_phase10 --live
    Confirm-TraceXStep 'HTTP verification'
    Write-Output 'TraceX dashboard  http://127.0.0.1:8001/'
} else {
    & $python -m backend.serve
    Confirm-TraceXStep 'application startup'
}

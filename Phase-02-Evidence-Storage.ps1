# Phase 02 | Evidence Storage
# Apply migrations and verify evidence storage.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = '.\.venv\Scripts\python.exe'
docker compose up -d --wait db
if ($LASTEXITCODE) { throw 'Check Docker Desktop' }
& $python -m pytest -q
if ($LASTEXITCODE) { throw 'Tests failed' }
& $python -m alembic upgrade head
if ($LASTEXITCODE) { throw 'Migration failed' }
& $python -m backend.check_phase02
if ($LASTEXITCODE) { throw 'Database verification failed' }

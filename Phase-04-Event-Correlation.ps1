# Phase 04 | Event Correlation
# Link events and calculate incident risk.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = '.\.venv\Scripts\python.exe'
docker compose up -d --wait db
if ($LASTEXITCODE) { throw 'Check Docker Desktop' }
& $python -m pytest -q
if ($LASTEXITCODE) { throw 'Tests failed' }
& .\node_modules\.bin\vite.cmd build frontend
if ($LASTEXITCODE) { throw 'Dashboard build failed' }
& $python -m alembic upgrade head
if ($LASTEXITCODE) { throw 'Migration failed' }
& $python -m backend.check_phase04
if ($LASTEXITCODE) { throw "PostgreSQL correlation failed" }
& $python -m backend.serve



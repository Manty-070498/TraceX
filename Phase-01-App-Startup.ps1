# Phase 01 | App Startup
# Build the dashboard and start the local API.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
docker compose up -d --wait db
if ($LASTEXITCODE) { Write-Warning 'Docker unavailable. Starting dashboard for diagnostics.' }
& .\node_modules\.bin\vite.cmd build frontend
if ($LASTEXITCODE) { throw 'Frontend build failed' }
& .\.venv\Scripts\python.exe -m backend.serve



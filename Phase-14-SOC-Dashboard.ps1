# Phase 14 | SOC Dashboard
# Check sign-in, dashboard charts and sign-out.
param([switch]$VerifyOnly,[string]$Manager='')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$python='.\.venv\Scripts\python.exe'
if (!$VerifyOnly) {
    & $python -m pytest -q
    if ($LASTEXITCODE) { throw 'Backend checks failed.' }
    node --test tests/timeline.test.js tests/markdown.test.js tests/investigate.test.js
    if ($LASTEXITCODE) { throw 'Frontend checks failed.' }
    & .\Phase-13-Docker-Deployment.ps1 -Manager $Manager
}
& $python -m backend.check_phase14 --live
if ($LASTEXITCODE) { throw 'Dashboard verification failed.' }
Write-Host 'Phase 14 ready at http://127.0.0.1:8001/'


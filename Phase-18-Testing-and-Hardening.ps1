# Phase 18 | Testing and Hardening
# Check dependencies, package source and verify security headers.
param([switch]$VerifyOnly,[switch]$CheckOnly,[string]$Manager='')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$python='.\.venv\Scripts\python.exe'
if (!$VerifyOnly) {
    & $python -m pip check
    if ($LASTEXITCODE) { throw 'Dependency check failed' }
    & $python tools/package_release.py
    if ($LASTEXITCODE) { throw 'Release check failed' }
}
if ($CheckOnly) {
    & $python -m pytest -q
    if ($LASTEXITCODE) { throw 'Backend tests failed' }
    node --test tests/timeline.test.js tests/markdown.test.js tests/investigate.test.js
    if ($LASTEXITCODE) { throw 'Frontend tests failed' }
    & .\node_modules\.bin\vite.cmd build frontend
    if ($LASTEXITCODE) { throw 'Frontend build failed' }
    return
}
& .\Phase-17-Roles-and-Audit.ps1 -Manager $Manager -VerifyOnly:$VerifyOnly
& $python -m backend.check_phase18
if ($LASTEXITCODE) { throw 'Phase 18 verification failed' }
Write-Host 'Phase 18 ready at http://127.0.0.1:8001/'


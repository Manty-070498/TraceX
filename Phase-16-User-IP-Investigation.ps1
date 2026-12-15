# Phase 16 | User IP Investigation
# Verify user and IP searches and activity profiles.
param([switch]$VerifyOnly,[string]$Manager='')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
& .\Phase-15-Case-Management.ps1 -Manager $Manager -VerifyOnly:$VerifyOnly
& .\.venv\Scripts\python.exe -m backend.check_phase16 --live
if ($LASTEXITCODE) { throw 'Investigation verification failed.' }
Write-Host 'Phase 16 ready at http://127.0.0.1:8001/'


# Phase 17 | Roles and Audit
# Check role access, notifications and audit history.
param([switch]$VerifyOnly,[string]$Manager='')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
& .\Phase-16-User-IP-Investigation.ps1 -Manager $Manager -VerifyOnly:$VerifyOnly
& .\.venv\Scripts\python.exe -m backend.check_phase17 --live
if ($LASTEXITCODE) { throw 'Access and notification verification failed.' }
Write-Host 'Phase 17 ready at http://127.0.0.1:8001/'


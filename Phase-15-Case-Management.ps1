# Phase 15 | Case Management
# Verify case access and the incident queue.
param([switch]$VerifyOnly,[string]$Manager='')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
& .\Phase-14-SOC-Dashboard.ps1 -Manager $Manager -VerifyOnly:$VerifyOnly
& .\.venv\Scripts\python.exe -m backend.check_phase15 --live
if ($LASTEXITCODE) { throw 'Case verification failed.' }
Write-Host 'Phase 15 ready at http://127.0.0.1:8001/'


# Phase 12.1 | AI Copilot
# Check interactive analyst chat and launch the AI workflow.
param([switch]$VerifyOnly,[switch]$Offline,[string]$Manager='')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
if ($VerifyOnly) {
    & .\.venv\Scripts\python.exe -m backend.check_copilot
    if ($LASTEXITCODE) { throw 'Copilot check failed. See message above.' }
    return
}
& .\Phase-12-Local-AI.ps1 -Manager $Manager -Offline:$Offline

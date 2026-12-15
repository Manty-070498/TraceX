# Phase 13 | Docker Deployment
# Build, deploy or verify Docker services.
param(
    [switch]$Prepare,
    [switch]$Start,
    [switch]$VerifyOnly,
    [switch]$Stop,
    [string]$Manager=''
)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$action='deploy'
if ($Prepare) { $action='prepare' }
if ($Start) { $action='start' }
if ($VerifyOnly) { $action='verify' }
if ($Stop) { $action='stop' }
$parameters=@('-m','backend.deploy',$action)
if ($Manager) { $parameters+=@('--manager',$Manager) }
& .\.venv\Scripts\python.exe @parameters
if ($LASTEXITCODE) { throw 'Phase 13 did not finish. Check the message above.' }

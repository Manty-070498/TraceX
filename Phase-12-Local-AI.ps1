# Phase 12 | Local AI
# Configure or check local AI incident analysis.
param([switch]$SetupAI,[switch]$VerifyOnly,[switch]$Offline,[string]$Manager='')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$python='.\.venv\Scripts\python.exe'
$env:TRACEX_OLLAMA_MODEL='qwen2.5:0.5b'
if ($Offline) { Remove-Item Env:TRACEX_OLLAMA_MODEL -ErrorAction SilentlyContinue }
if ($SetupAI) {
    if ($Offline) { throw 'Use -SetupAI or -Offline separately.' }
    $cli=Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
    if (!(Test-Path $cli)) {
        $found=Get-Command ollama.exe -ErrorAction SilentlyContinue
        if ($found) { $cli=$found.Source }
    }
    if (!(Test-Path $cli)) {
        winget install --id Ollama.Ollama --exact --source winget
        if ($LASTEXITCODE -ne 0 -or !(Test-Path $cli)) {
            throw 'Install from https://ollama.com/download/windows and retry -SetupAI.'
        }
    }
    function Test-TraceXLocalModelService {
        try {
            $null=Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 3
            return $true
        } catch { return $false }
    }
    if (!(Test-TraceXLocalModelService)) {
        for ($i=0; $i -lt 15; $i++) {
            if (Test-TraceXLocalModelService) { break }
            Start-Sleep -Seconds 1
        }
    }
    if (!(Test-TraceXLocalModelService)) { throw 'Start the Ollama app and retry -SetupAI.' }
    $env:OLLAMA_HOST='127.0.0.1:11434'
    & $cli pull $env:TRACEX_OLLAMA_MODEL
    if ($LASTEXITCODE) { throw 'Model download failed. Retry when online.' }
    & $python -c 'from backend.local_ai import readiness;print(readiness())'
    return
}
if ($VerifyOnly) {
    & $python -m backend.check_phase12 --live
    if ($LASTEXITCODE) { throw 'Live AI ranking not verified.' }
    return
}
& $python -m backend.check_phase12
if ($LASTEXITCODE) { Write-Warning 'Preflight incomplete. Checking database during startup.' }
& .\Phase-11-Live-Wazuh.ps1 -Manager $Manager

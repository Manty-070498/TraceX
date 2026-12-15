$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
& .\.venv\Scripts\python.exe -m backend.wazuh_live @args
if ($LASTEXITCODE) { throw 'Check Docker Desktop and the running Wazuh manager.' }

$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .venv\Scripts\python.exe)) {
    py -3.14 -m venv .venv
    if ($LASTEXITCODE) { throw 'Python 3.14 required' }
}
$python='.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.lock
if ($LASTEXITCODE) { throw 'Python package installation failed' }
npm.cmd ci --no-audit --no-fund
if ($LASTEXITCODE) { throw 'npm install failed' }
if (!(Test-Path .env)) {
    $key = & $python -c 'import secrets;print(secrets.token_hex(32))'
    if ($LASTEXITCODE -or !$key) { throw 'Password creation failed' }
    "TRACEX_PASSWORD=$key" | Set-Content .env -Encoding ascii
}
& $python -m backend.access
if ($LASTEXITCODE) { throw 'Access setup failed' }

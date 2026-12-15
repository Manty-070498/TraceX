# Phase 00 | Tool Setup
# Install dependencies and check Docker and PostgreSQL.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Check-Result { if ($LASTEXITCODE -ne 0) { throw "Phase 00 stopped. Fix the error above and rerun." } }
if (!(Test-Path .venv\Scripts\python.exe)) {
    py -3.14 -m venv .venv
    Check-Result
}
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install fastapi uvicorn pandas sqlalchemy "psycopg[binary]" alembic reportlab pytest httpx
Check-Result
& $python -c "import fastapi,uvicorn,pandas,sqlalchemy,psycopg,alembic,reportlab,pytest,httpx"
Check-Result
& $python -m pip freeze | Set-Content requirements.lock -Encoding ascii
Check-Result
if (!(Test-Path package.json)) {
    '{"name":"tracex","private":true,"type":"module"}' | Set-Content package.json -Encoding ascii
}
npm.cmd install react react-dom d3 tailwindcss @tailwindcss/vite vite @vitejs/plugin-react
Check-Result
node --input-type=module -e "for(const m of ['react','react-dom','d3','tailwindcss','@tailwindcss/vite','vite','@vitejs/plugin-react']) await import(m)"
Check-Result
docker info --format '{{.ServerVersion}}'
Check-Result
if (!(Test-Path .env)) {
    $key = & $python -c "import secrets; print(secrets.token_hex(32))"
    Check-Result
    "TRACEX_PASSWORD=$key" | Set-Content .env -Encoding ascii
}
docker compose up -d --wait db
Check-Result
& $python -c "import psycopg,pathlib; key=pathlib.Path('.env').read_text().strip().split('=',1)[1]; db=psycopg.connect(host='127.0.0.1',port=55432,user='tracex',dbname='tracex',password=key); assert db.execute('SELECT 1').fetchone()==(1,); db.close()"
Check-Result
Write-Output 'Phase 00 passed. Ready for Phase 01.'

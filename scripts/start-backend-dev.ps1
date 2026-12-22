$ErrorActionPreference = "Stop"
$repositoryRoot = Split-Path -Parent $PSScriptRoot
$backendDirectory = Join-Path $repositoryRoot "backend"
$databasePath = Join-Path $backendDirectory "taskpilot-dev.db"
$databaseUrlPath = $databasePath.Replace("\", "/")

$env:DATABASE_URL = "sqlite+aiosqlite:///$databaseUrlPath"
$env:PYTHONPATH = $backendDirectory

Push-Location $backendDirectory
try {
    & (Join-Path $repositoryRoot ".venv\Scripts\python.exe") -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) {
        throw "Alembic migration failed with exit code $LASTEXITCODE"
    }

    & (Join-Path $repositoryRoot ".venv\Scripts\python.exe") -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
}
finally {
    Pop-Location
}

$ErrorActionPreference = "Stop"

$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $Root

function Ask($Prompt, $Default) {
    $Value = Read-Host "$Prompt [$Default]"
    if ([string]::IsNullOrWhiteSpace($Value)) { return $Default }
    return $Value
}

function Set-EnvValue($Key, $Value) {
$Script = @"
import sys
from app.utils.env import set_env_value
set_env_value(".env", sys.argv[1], sys.argv[2])
"@
    $Script | & ".venv\Scripts\python.exe" - $Key $Value
}

Write-Host "EasyRealBackend initializer"

$PythonCandidates = @("python3.13", "python3.12", "python3.11", "python")
$Python = $null
foreach ($Candidate in $PythonCandidates) {
    if (Get-Command $Candidate -ErrorAction SilentlyContinue) {
        $Python = $Candidate
        break
    }
}
if (-not $Python) { throw "Python 3.11+ is required." }

& $Python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)"
if ($LASTEXITCODE -ne 0) { throw "Python 3.11+ is required." }

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating Python virtual environment in .venv"
    & $Python -m venv .venv
} else {
    Write-Host "Using existing .venv"
}

& ".venv\Scripts\python.exe" -m pip install --upgrade pip
& ".venv\Scripts\python.exe" -m pip install -r requirements.txt

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    $Secret = & ".venv\Scripts\python.exe" -c "import secrets; print(secrets.token_urlsafe(48))"
    Set-EnvValue "SECRET_KEY" $Secret
    Write-Host "Created .env from .env.example with a generated SECRET_KEY"
} else {
    Write-Host ".env already exists; keeping existing values"
}

$ServiceName = Ask "Project/backend service name" "easyrealbackend"
$ApiHost = Ask "Internal API host" "127.0.0.1"
$ApiPort = Ask "Internal API port" "8000"
$PublicDomain = Ask "Optional public domain, blank for none" ""

Set-EnvValue "SERVICE_NAME" $ServiceName
Set-EnvValue "API_HOST" $ApiHost
Set-EnvValue "API_PORT" $ApiPort
Set-EnvValue "PUBLIC_DOMAIN" $PublicDomain
Set-EnvValue "APP_ENV" "local"
Set-EnvValue "BIND_PUBLIC" "false"
Set-EnvValue "DATABASE_URL" "sqlite:///./easyrealbackend.sqlite3"
if (-not [string]::IsNullOrWhiteSpace($PublicDomain)) {
    Set-EnvValue "TRUSTED_HOSTS" "127.0.0.1,localhost,$PublicDomain"
}

if (Get-Command git -ErrorAction SilentlyContinue) {
    git rev-parse --is-inside-work-tree *> $null
    if ($LASTEXITCODE -eq 0) {
        $CustomBranch = Ask "Local customization branch" "easyreal-custom"
        Set-EnvValue "CUSTOM_BRANCH" $CustomBranch
        git show-ref --verify --quiet "refs/heads/$CustomBranch"
        if ($LASTEXITCODE -ne 0) { git branch $CustomBranch 2>$null }
    } else {
        Set-EnvValue "CUSTOM_BRANCH" "easyreal-custom"
    }
} else {
    Set-EnvValue "CUSTOM_BRANCH" "easyreal-custom"
}

Write-Host "Initializing database and access-control defaults"
& ".venv\Scripts\python.exe" -m app.db.init_db --skip-admin

$CreateAdmin = Ask "Create the first admin user now? Required for admin APIs" "Y"
if ($CreateAdmin -match "^[Yy]") {
    & ".venv\Scripts\python.exe" -m app.db.init_db
}

$GenerateSchema = Ask "Generate custom tables and CRUD endpoints from a schema file now?" "N"
if ($GenerateSchema -match "^[Yy]") {
    $SchemaPath = Ask "Schema path" "schemas/example.schema.json"
    & ".venv\Scripts\python.exe" -m app.generator.cli $SchemaPath
}

Write-Host "Windows initialization complete."
Write-Host "Linux-only systemd/firewall setup is intentionally skipped on Windows."
Write-Host "Start locally with: .venv\Scripts\python.exe -m uvicorn app.main:app --host $ApiHost --port $ApiPort"

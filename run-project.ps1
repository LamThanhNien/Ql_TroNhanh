param(
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

# ─── Helper functions ─────────────────────────────────────────────────────────

function Write-Step {
    param([Parameter(Mandatory)][string]$Message)
    Write-Host "[run-project] $Message" -ForegroundColor Cyan
}

function Test-CommandExists {
    param([Parameter(Mandatory)][string]$Name)
    return [bool](Get-Command $Name -ErrorAction SilentlyContinue)
}

function New-StrongSecretKey {
    $bytes = New-Object byte[] 32
    [System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
    return -join ($bytes | ForEach-Object { $_.ToString("x2") })
}

function Update-SessionPath {
    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $combined = @($machinePath, $userPath) | Where-Object { $_ -and $_.Trim() }
    $env:Path = [string]::Join(";", $combined)
}

function Invoke-NativeCommand {
    param(
        [Parameter(Mandatory)][string]$FilePath,
        [string[]]$ArgumentList = @(),
        [string]$WorkingDirectory,
        [switch]$DryRun
    )

    $displayCommand = $FilePath
    if ($ArgumentList.Count -gt 0) {
        $displayCommand = "$FilePath $(($ArgumentList | ForEach-Object { if ($_ -match '\s') { '"{0}"' -f $_ } else { $_ } }) -join ' ')"
    }

    if ($WorkingDirectory) { Write-Step "Running in ${WorkingDirectory}: $displayCommand" }
    else { Write-Step "Running: $displayCommand" }

    if ($DryRun) { return }

    $originalLocation = Get-Location
    try {
        if ($WorkingDirectory) { Set-Location -LiteralPath $WorkingDirectory }
        & $FilePath @ArgumentList
        if ($LASTEXITCODE -ne 0) { throw "Command failed with exit code ${LASTEXITCODE}: $displayCommand" }
    }
    finally { Set-Location -LiteralPath $originalLocation }
}

function Install-WingetPackage {
    param([Parameter(Mandatory)][string]$PackageId, [switch]$DryRun)

    if (-not (Test-CommandExists -Name "winget")) {
        throw "winget was not found. Install App Installer from Microsoft Store, then run this launcher again."
    }
    Invoke-NativeCommand -FilePath "winget" -ArgumentList @(
        "install", "--id", $PackageId, "-e", "--silent",
        "--accept-package-agreements", "--accept-source-agreements"
    ) -DryRun:$DryRun
}

# ─── Prerequisite checks ─────────────────────────────────────────────────────

function Ensure-PythonInstalled {
    param([switch]$DryRun)
    if (Test-CommandExists -Name "python") { Write-Step "Python is already available."; return }
    Write-Step "Python was not found. Installing Python 3.11 with winget."
    Install-WingetPackage -PackageId "Python.Python.3.11" -DryRun:$DryRun
    Update-SessionPath
    if (-not $DryRun -and -not (Test-CommandExists -Name "python")) {
        throw "Python installation finished but the python command is still unavailable. Open a new terminal and run the launcher again."
    }
}

function Ensure-PipAvailable {
    param([switch]$DryRun)
    if ($DryRun) { Write-Step "Dry run: would verify that pip is available."; return }
    & python -m pip --version *> $null
    if ($LASTEXITCODE -eq 0) { Write-Step "pip is already available."; return }
    Write-Step "pip was not found. Bootstrapping pip with ensurepip."
    Invoke-NativeCommand -FilePath "python" -ArgumentList @("-m", "ensurepip", "--upgrade")
}

function Ensure-NodeInstalled {
    param([switch]$DryRun)
    if ((Test-CommandExists -Name "node") -and (Test-CommandExists -Name "npm")) { Write-Step "Node.js and npm are already available."; return }
    Write-Step "Node.js or npm was not found. Installing Node.js LTS with winget."
    Install-WingetPackage -PackageId "OpenJS.NodeJS.LTS" -DryRun:$DryRun
    Update-SessionPath
    if (-not $DryRun -and (-not (Test-CommandExists -Name "node") -or -not (Test-CommandExists -Name "npm"))) {
        throw "Node.js installation finished but node/npm are still unavailable. Open a new terminal and run the launcher again."
    }
}

# ─── Setup ────────────────────────────────────────────────────────────────────

$backendDir  = Join-Path $repoRoot "Backend"
$frontendDir = Join-Path $repoRoot "Frontend"
$iotDir      = Join-Path $repoRoot "services\mqtt-broker"
$iotBackendDir = Join-Path $iotDir "backend"
$iotEnvPath  = Join-Path $iotDir ".env"

Write-Step "Project root: $repoRoot"

Ensure-PythonInstalled -DryRun:$DryRun
Ensure-PipAvailable -DryRun:$DryRun
Ensure-NodeInstalled -DryRun:$DryRun

# Backend .env
$envPath = Join-Path $backendDir ".env"
$envExamplePath = Join-Path $backendDir ".env.example"
if (Test-Path -LiteralPath $envPath) {
    Write-Step "Backend .env already exists."
}
else {
    $secretKey = New-StrongSecretKey
    Write-Step "Creating missing backend .env file from the PostgreSQL template."
    if (-not $DryRun) {
        if (Test-Path -LiteralPath $envExamplePath) {
            $envContent = Get-Content -LiteralPath $envExamplePath -Raw
            $envContent = $envContent -replace "(?m)^SECRET_KEY=.*$", "SECRET_KEY=$secretKey"
            $envContent | Set-Content -LiteralPath $envPath -Encoding ASCII
        }
        else {
            @"
DATABASE_URL=postgresql+asyncpg://quanlytro:quanlytro_dev@localhost:5432/quanlytro
SECRET_KEY=$secretKey
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=7
UPLOAD_DIR=uploads
"@ | Set-Content -LiteralPath $envPath -Encoding ASCII
        }
    }
}

# Uploads directory
$uploadsDir = Join-Path $backendDir "uploads"
if (-not (Test-Path -LiteralPath $uploadsDir)) {
    Write-Step "Creating directory: $uploadsDir"
    if (-not $DryRun) { New-Item -ItemType Directory -Path $uploadsDir | Out-Null }
}

# Dependencies
Invoke-NativeCommand -FilePath "python" -ArgumentList @("-m", "pip", "install", "--upgrade", "pip") -DryRun:$DryRun
Invoke-NativeCommand -FilePath "python" -ArgumentList @("-m", "pip", "install", "-r", "requirements.txt") -WorkingDirectory $backendDir -DryRun:$DryRun
Invoke-NativeCommand -FilePath "npm" -ArgumentList @("install") -WorkingDirectory $frontendDir -DryRun:$DryRun
Invoke-NativeCommand -FilePath "python" -ArgumentList @("-m", "pip", "install", "-r", "requirements.txt") -WorkingDirectory $iotDir -DryRun:$DryRun

# ─── Launch ───────────────────────────────────────────────────────────────────

function Start-CommandWindow {
    param(
        [Parameter(Mandatory)][string]$Title,
        [Parameter(Mandatory)][string]$WorkingDirectory,
        [Parameter(Mandatory)][string]$Command,
        [switch]$DryRun
    )
    Write-Step "Opening $Title window."
    if ($DryRun) { Write-Step "Dry run: would start '$Command' in $WorkingDirectory"; return }

    $escapedTitle = $Title -replace "'", "''"
    $escapedDir   = $WorkingDirectory -replace "'", "''"
    $psCommand = "& { Set-Location -LiteralPath '$escapedDir'; `$Host.UI.RawUI.WindowTitle = '$escapedTitle'; $Command }"

    Start-Process -FilePath "powershell" -ArgumentList @(
        "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $psCommand
    ) | Out-Null
}

$backendCmd  = "python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001"
$frontendCmd = "npm run dev"
$iotCmd      = "python run.py"

Start-CommandWindow -Title "QuanLyTro Backend"  -WorkingDirectory $backendDir  -Command $backendCmd  -DryRun:$DryRun
Start-CommandWindow -Title "QuanLyTro Frontend" -WorkingDirectory $frontendDir -Command $frontendCmd -DryRun:$DryRun
if (Test-Path -LiteralPath $iotEnvPath) {
    Start-CommandWindow -Title "QuanLyTro IoT Service" -WorkingDirectory $iotBackendDir -Command $iotCmd -DryRun:$DryRun
}

Write-Step "Frontend URL: http://127.0.0.1:3000"
Write-Step "Backend URL:  http://127.0.0.1:8001"
if (Test-Path -LiteralPath $iotEnvPath) {
    Write-Step "IoT URL:      http://127.0.0.1:5000"
}
else {
    Write-Step "IoT service was not started because services\mqtt-broker\.env is missing."
    Write-Step "Prepare services\mqtt-broker\.env and TimescaleDB separately before launching IoT."
}

if ($DryRun) { Write-Step "Dry run complete." }
elseif (Test-Path -LiteralPath $iotEnvPath) {
    Write-Step "Launcher finished. Backend, frontend, and IoT service were started in separate windows."
}
else {
    Write-Step "Launcher finished. Backend and frontend were started in separate windows; IoT startup was skipped."
}

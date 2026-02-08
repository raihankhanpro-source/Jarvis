# JARVIS PC Agent Windows Installer
# Run this PowerShell script as Administrator on your Windows PC

$ErrorActionPreference = "Stop"

Write-Host "🚀 Installing JARVIS PC Agent..." -ForegroundColor Cyan

# Check if running as admin
if (-NOT ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Error "Please run this script as Administrator"
    exit 1
}

# Create directories
$JARVIS_DIR = "$env:USERPROFILE\JARVIS"
$AGENT_DIR = "$JARVIS_DIR\pc-agent"
$LOGS_DIR = "$JARVIS_DIR\logs"
$SCREENSHOTS_DIR = "$JARVIS_DIR\screenshots"
$DOWNLOADS_DIR = "$JARVIS_DIR\downloads"

New-Item -ItemType Directory -Force -Path $AGENT_DIR, $LOGS_DIR, $SCREENSHOTS_DIR, $DOWNLOADS_DIR | Out-Null

Write-Host "📁 Created directories in $JARVIS_DIR" -ForegroundColor Green

# Check Python installation
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Host "📦 Python not found. Please install Python 3.11+ from python.org" -ForegroundColor Yellow
    Start-Process "https://www.python.org/downloads/"
    exit 1
}

Write-Host "✅ Python found: $($python.Source)" -ForegroundColor Green

# Create virtual environment
Write-Host "🐍 Creating virtual environment..." -ForegroundColor Cyan
& python -m venv "$AGENT_DIR\venv"

# Activate and install dependencies
Write-Host "📦 Installing dependencies..." -ForegroundColor Cyan
& "$AGENT_DIR\venv\Scripts\pip.exe" install --upgrade pip
& "$AGENT_DIR\venv\Scripts\pip.exe" install websockets pyautogui psutil Pillow requests selenium webdriver-manager pyperclip keyboard mouse pygetwindow pywin32 pywinauto

Write-Host "✅ Dependencies installed" -ForegroundColor Green

# Get Brain URL
$brainUrl = Read-Host "Enter your JARVIS Brain URL (e.g., ws://100.x.x.x:8000)"
if (-not $brainUrl) {
    $brainUrl = "ws://localhost:8000"
}

# Create agent config
$envContent = @"
JARVIS_AGENT_ID=pc-main
JARVIS_BRAIN_URL=$brainUrl/ws/agent/
JARVIS_SCREENSHOT_DIR=$SCREENSHOTS_DIR
JARVIS_DOWNLOAD_DIR=$DOWNLOADS_DIR
JARVIS_TAILSCALE=false
"@

$envContent | Out-File -FilePath "$AGENT_DIR\.env" -Encoding UTF8

Write-Host "✅ Configuration saved" -ForegroundColor Green

# Copy agent files (user should copy main.py and requirements.txt)
Write-Host "" -ForegroundColor Yellow
Write-Host "⚠️ Please copy the following files to $AGENT_DIR:" -ForegroundColor Yellow
Write-Host "  - main.py" -ForegroundColor Yellow
Write-Host "  - requirements.txt" -ForegroundColor Yellow
Write-Host ""

# Create startup script
$startupScript = @"
@echo off
cd /d "$AGENT_DIR"
call venv\Scripts\activate.bat
python main.py
"@

$startupScript | Out-File -FilePath "$AGENT_DIR\start.bat" -Encoding ASCII

# Create Windows Service (using nssm)
Write-Host "🔧 Setting up Windows Service..." -ForegroundColor Cyan

# Download nssm
$nssmUrl = "https://nssm.cc/release/nssm-2.24.zip"
$nssmZip = "$env:TEMP\nssm.zip"
$nssmDir = "$env:TEMP\nssm"

try {
    Invoke-WebRequest -Uri $nssmUrl -OutFile $nssmZip -UseBasicParsing
    Expand-Archive -Path $nssmZip -DestinationPath $nssmDir -Force
    
    $nssmExe = if ([Environment]::Is64BitOperatingSystem) {
        "$nssmDir\nssm-2.24\win64\nssm.exe"
    } else {
        "$nssmDir\nssm-2.24\win32\nssm.exe"
    }
    
    # Install service
    & $nssmExe install JARVIS-Agent "$AGENT_DIR\start.bat"
    & $nssmExe set JARVIS-Agent DisplayName "JARVIS PC Agent"
    & $nssmExe set JARVIS-Agent Description "JARVIS PC Automation Agent"
    & $nssmExe set JARVIS-Agent Start SERVICE_AUTO_START
    
    Write-Host "✅ Windows Service installed" -ForegroundColor Green
    Write-Host "   Service name: JARVIS-Agent" -ForegroundColor Gray
    
    # Start service
    Start-Service JARVIS-Agent
    Write-Host "🚀 Service started!" -ForegroundColor Green
    
} catch {
    Write-Host "⚠️ Could not install Windows Service. You can start manually with start.bat" -ForegroundColor Yellow
}

# Cleanup
Remove-Item $nssmZip -ErrorAction SilentlyContinue
Remove-Item $nssmDir -Recurse -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "✅ JARVIS PC Agent installed!" -ForegroundColor Green
Write-Host ""
Write-Host "📁 Installation directory: $AGENT_DIR" -ForegroundColor Gray
Write-Host "📊 Screenshots: $SCREENSHOTS_DIR" -ForegroundColor Gray
Write-Host "⬇️ Downloads: $DOWNLOADS_DIR" -ForegroundColor Gray
Write-Host ""
Write-Host "🎮 Usage:" -ForegroundColor Cyan
Write-Host "  - Start: net start JARVIS-Agent" -ForegroundColor Gray
Write-Host "  - Stop: net stop JARVIS-Agent" -ForegroundColor Gray
Write-Host "  - Logs: $LOGS_DIR" -ForegroundColor Gray
Write-Host ""
Write-Host "📱 Send commands via Telegram or use the Web Dashboard!" -ForegroundColor Cyan

Pause

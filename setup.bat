@echo off
setlocal EnableExtensions
title AI Reels Bot - One Click Setup
cd /d "%~dp0"
echo ================================================================
echo   AI REELS BOT - ONE CLICK SETUP
echo ================================================================
echo.
if not exist requirements.txt (
  echo Please EXTRACT the zip first, then run setup.bat from the extracted folder.
  pause
  exit /b 1
)

set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python --version >nul 2>&1 && set "PY=python"

set "RESTART=0"
set "MANUAL=0"
where winget >nul 2>&1
if errorlevel 1 (set "HAVE_WINGET=0") else (set "HAVE_WINGET=1")

if not defined PY call :install Python.Python.3.11 Python
where git >nul 2>&1 || call :install Git.Git Git
where gh >nul 2>&1 || call :install GitHub.cli GitHub-CLI

if "%MANUAL%"=="1" (
  echo.
  echo Install the missing tools manually, then run setup.bat again.
  pause
  exit /b 1
)
if "%RESTART%"=="1" (
  echo.
  echo Tools were installed. CLOSE this window and double-click setup.bat again
  echo so Windows picks them up. Setup will continue from there.
  pause
  exit /b 0
)

echo Installing Python packages...
%PY% -m pip install --upgrade pip --quiet
%PY% -m pip install -r requirements.txt --quiet
if errorlevel 1 (
  echo Package install failed. Check your internet connection and retry.
  pause
  exit /b 1
)

gh auth status >nul 2>&1
if errorlevel 1 (
  echo.
  echo Logging in to GitHub. Follow the prompts, a browser window will open.
  gh auth login -h github.com -p https -w -s repo,workflow
  if errorlevel 1 (
    echo GitHub login failed.
    pause
    exit /b 1
  )
)

%PY% setup_wizard.py
echo.
pause
exit /b 0

:install
if "%HAVE_WINGET%"=="0" (
  echo [!] %~2 is missing and winget is not available on this PC.
  set "MANUAL=1"
  exit /b 0
)
echo Installing %~2 ...
winget install -e --id %~1 --accept-package-agreements --accept-source-agreements
set "RESTART=1"
exit /b 0

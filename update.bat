@echo off
setlocal EnableExtensions
title AI Reels Bot - Update GitHub
cd /d "%~dp0"
echo Pushing the updated files to your GitHub repo...
git checkout -- posted.json >nul 2>&1
git checkout -- series.json >nul 2>&1
git add -A
git commit -m "Update: series planner, human voice, better edit"
git pull --rebase origin main
git push origin main
if errorlevel 1 (
  echo.
  echo Push failed. Copy the message above and send it to me.
) else (
  echo.
  echo Done. Open your repo, go to Actions, Auto AI Reels, Run workflow.
)
pause

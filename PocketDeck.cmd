@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python -m pocketdeck %*
) else (
  py -3 -m pocketdeck %*
)
if errorlevel 1 pause

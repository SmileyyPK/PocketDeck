@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% -m venv .venv || goto fail
.venv\Scripts\python.exe -m pip install "pyinstaller>=6.10,<7" pillow -r requirements.txt || goto fail
.venv\Scripts\python.exe -m unittest -v || goto fail
.venv\Scripts\python.exe packaging\build.py Windows || goto fail
echo Built and smoke-tested dist\upload\PocketDeck-Windows.exe
pause
exit /b 0
:fail
echo Build failed. Install Python 3.12 and check your internet connection.
pause
exit /b 1

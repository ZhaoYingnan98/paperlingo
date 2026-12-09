@echo off
setlocal
cd /d "%~dp0"

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"

if not defined PY goto nopython

echo Starting PaperLingo...
"%PY%" app.py
echo.
echo PaperLingo stopped. Press any key to close.
pause >nul
exit /b 0

:nopython
echo Python 3.9+ was not found.
echo Download it from https://www.python.org/downloads/
echo During setup, tick "Add python.exe to PATH".
echo.
pause

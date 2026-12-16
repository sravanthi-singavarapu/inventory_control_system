@echo off
cd /d "%~dp0"
where pythonw >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    start "" pythonw "%~dp0desktop_app.py"
    exit /b 0
)
where python >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    python "%~dp0desktop_app.py"
    exit /b %ERRORLEVEL%
)
echo Python 3.10 or newer was not found on PATH.
echo Please install Python from https://www.python.org/downloads/ and try again.
pause
exit /b 1

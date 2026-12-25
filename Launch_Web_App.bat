@echo off
setlocal
cd /d "%~dp0"

echo ===================================================
echo   Inventory ^& Stock Control System - Web Launcher
echo ===================================================

set "PY_CMD=python"
if exist ".venv\Scripts\python.exe" (
    set "PY_CMD=.venv\Scripts\python.exe"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        where py >nul 2>nul
        if errorlevel 1 (
            echo [ERROR] Python 3.10+ was not found on PATH.
            echo Install Python from https://www.python.org/downloads/ and enable "Add Python to PATH".
            pause
            exit /b 1
        )
        set "PY_CMD=py -3"
    )
)

%PY_CMD% -c "import fastapi, uvicorn, httpx" >nul 2>nul
if errorlevel 1 (
    echo Required web dependencies not found. Creating .venv and installing requirements...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    set "PY_CMD=.venv\Scripts\python.exe"
    %PY_CMD% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies from requirements.txt.
        pause
        exit /b 1
    )
)

%PY_CMD% seed_data.py
if errorlevel 1 (
    echo [ERROR] Database initialization failed.
    pause
    exit /b 1
)

echo Launching Web Portal at http://127.0.0.1:8050 ...
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:8050"
%PY_CMD% -m uvicorn api:app --host 127.0.0.1 --port 8050
if errorlevel 1 (
    echo [ERROR] Web server exited with an error.
    pause
)

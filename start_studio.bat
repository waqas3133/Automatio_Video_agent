@echo off
title Uncovered Power Studio - Automated Documentary Generator
chcp 65001 >nul
color 0F

echo ======================================================================
echo    UNCOVERED POWER STUDIO - LOCAL PRODUCTION AGENT
echo ======================================================================
echo.

:: 1. Navigate to script directory
cd /d "%~dp0"

:: 2. Activate Python Virtual Environment if present
if exist "venv\Scripts\activate.bat" (
    echo [*] Activating virtual environment (venv)...
    call "venv\Scripts\activate.bat"
) else if exist ".venv\Scripts\activate.bat" (
    echo [*] Activating virtual environment (.venv)...
    call ".venv\Scripts\activate.bat"
) else (
    echo [*] Using system Python environment...
)

:: 3. Verify Python availability
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [!] ERROR: Python was not found in your PATH.
    echo     Please install Python 3.10+ from https://www.python.org/
    echo.
    pause
    exit /b 1
)

:: 4. Check & install requirements if missing
echo [*] Checking core dependencies...
python -c "import fastapi, uvicorn, requests, PIL, yaml" >nul 2>&1
if %errorlevel% neq 0 (
    echo [*] Installing missing dependencies from requirements.txt...
    python -m pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [!] Failed to install dependencies.
        pause
        exit /b 1
    )
)

:: 5. Launch default browser after 2 seconds
echo [*] Launching Web Dashboard in your browser...
start "" "http://localhost:8000"

:: 6. Start FastAPI Web UI server
echo [*] Starting local telemetry server on http://localhost:8000...
echo     (Keep this terminal window open while using the Studio)
echo.
python web_ui.py

:: 7. If the server exits, pause so user can inspect error
if %errorlevel% neq 0 (
    echo.
    echo [!] Server stopped with exit code %errorlevel%.
    pause
)

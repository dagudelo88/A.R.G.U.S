@echo off
TITLE A.R.G.U.S
echo =========================================
echo       Starting A.R.G.U.S...
echo =========================================
cd /d "%~dp0"

echo [INFO] Cleaning up old processes...
taskkill /F /IM node.exe >nul 2>&1
taskkill /F /IM python.exe >nul 2>&1
timeout /t 2 /nobreak >nul

IF EXIST "venv\Scripts\activate.bat" (
    echo [INFO] Activating virtual environment...
    call venv\Scripts\activate.bat
) ELSE (
    echo [WARNING] Virtual environment not found. Attempting with system Python...
)

python start.py

pause

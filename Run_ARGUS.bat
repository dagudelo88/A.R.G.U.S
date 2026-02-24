@echo off
TITLE A.R.G.U.S
echo =========================================
echo       Starting A.R.G.U.S...
echo =========================================
cd /d "%~dp0"

IF EXIST "venv\Scripts\activate.bat" (
    echo [INFO] Activating virtual environment...
    call venv\Scripts\activate.bat
) ELSE (
    echo [WARNING] Virtual environment not found. Attempting with system Python...
)

python run.py

pause

@echo off
echo =======================================================
echo   Setting up and running Tally to MongoDB Sync Tool
echo =======================================================

echo [1] Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH!
    echo Please install Python 3.9+ from https://www.python.org/
    pause
    exit /b 1
)

echo [2] Installing required libraries (requests, pymongo, python-dotenv)...
pip install -r requirements.txt

echo.
echo [3] Running Sync...
python main.py

echo.
pause

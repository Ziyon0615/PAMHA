@echo off
REM Mental Health Support System - Windows Startup Script

echo.
echo ================================================
echo   Mental Health Support System (Web App)
echo   Startup Script
echo ================================================
echo.

REM Check if Python is installed
set "PYTHON_CMD=py"
py --version >nul 2>&1
if errorlevel 1 (
    set "PYTHON_CMD=python"
    python --version >nul 2>&1
    if errorlevel 1 (
        echo ERROR: Python is not installed or not in PATH
        echo Please install Python 3.8+ from python.org
        pause
        exit /b 1
    )
)

REM Create virtual environment if it doesn't exist
if not exist "backend\venv" (
    echo Creating virtual environment...
    %PYTHON_CMD% -m venv backend\venv
)

REM Activate virtual environment
echo Activating virtual environment...
call backend\venv\Scripts\activate.bat

REM Install requirements
echo Installing dependencies...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

REM Initialize database
echo Initializing database...
cd backend
python -c "from app.models.database import init_db; init_db()"
cd ..

echo.
echo ================================================
echo   Starting Mental Health Support System
echo ================================================
echo.

echo Starting Backend + Frontend Server...
echo Application will be available at: http://localhost:8000
echo.

cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
pause

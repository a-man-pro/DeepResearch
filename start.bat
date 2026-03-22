@echo off
echo Starting DeepResearch...

if not exist .env (
    echo Creating .env file from .env.example...
    copy .env.example .env
    echo Please edit .env file with your configuration and run again.
    pause
    exit /b 1
)

echo Checking Python environment...
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is not installed. Please install Python 3.10+ first.
    pause
    exit /b 1
)

echo Installing dependencies...
pip install -r requirements.txt

echo Creating uploads directory...
if not exist uploads mkdir uploads

echo Starting server...
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

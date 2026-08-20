@echo off
REM Windows startup script for CVD Prediction Backend

cd /d "%~dp0"

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Install/upgrade dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Start the server
echo Starting CVD Prediction Backend...
echo.
echo API will be available at: http://localhost:5000
echo Swagger Documentation: http://localhost:5000/docs
echo.
python main.py

pause

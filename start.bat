@echo off
cd /d "%~dp0"

echo Checking Python...
python --version
if errorlevel 1 (
    echo Python not found. Install Python from python.org
    pause
    exit /b 1
)

echo.
echo Installing dependencies...
pip install -q -r requirements.txt

echo.
echo Starting Sasta Bazar...
echo.
echo OPEN IN BROWSER: http://127.0.0.1:8080
echo.
echo Press Ctrl+C to stop the server.
echo.
python app.py

pause

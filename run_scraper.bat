@echo off
echo ================================================
echo Aqar.fm Commercial Property Scraper
echo ================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.7+ and try again
    pause
    exit /b 1
)

echo Python found. Checking dependencies...

REM Install dependencies if requirements.txt exists
if exist requirements.txt (
    echo Installing/updating dependencies...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies
        pause
        exit /b 1
    )
    echo Dependencies installed successfully.
    echo.
)

echo Starting scraper...
echo.

REM Run the scraper with default settings
python run_scraper.py --verbose

echo.
echo ================================================
echo Scraping completed. Check the output files.
echo ================================================
pause
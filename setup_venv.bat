@echo off
REM =========================================================
REM  setup_venv.bat  —  One-time setup for F:\GDDC
REM  Run this ONCE to create venv and install requirements
REM =========================================================
echo.
echo  ===============================================
echo   Distributed Image Search  --  First-time Setup
echo   Project root: F:\GDDC
echo  ===============================================
echo.

cd /d F:\GDDC

python --version 2>nul
if errorlevel 1 (
    echo  ERROR: Python not found on PATH.
    echo  Download: https://www.python.org/downloads/
    pause & exit /b 1
)

if not exist "venv\" (
    echo  Creating virtual environment...
    python -m venv venv
) else (
    echo  Virtual environment already exists.
)

echo  Activating venv and upgrading pip...
call venv\Scripts\activate.bat
python -m pip install --upgrade pip --quiet

echo  Installing requirements...
pip install -r requirements.txt

echo.
echo  ===============================================
echo   Setup complete!
echo.
echo   NEXT: Run these .bat files in order:
echo     1_start_scheduler.bat
echo     2_start_worker1.bat
echo     3_start_worker2.bat
echo     4_start_master.bat
echo     5_start_client.bat
echo  ===============================================
echo.
pause

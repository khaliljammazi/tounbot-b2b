@echo off
setlocal
cd /d "%~dp0"

if exist ".python-embed\python.exe" (
    ".python-embed\python.exe" run.py
) else (
    python run.py
)

if errorlevel 1 (
    echo.
    echo TounBot could not start. Make sure MySQL is running in XAMPP.
    pause
)

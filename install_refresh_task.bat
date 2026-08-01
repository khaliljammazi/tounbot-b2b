@echo off
setlocal
cd /d "%~dp0"
schtasks /Create /F /SC WEEKLY /D SUN /ST 03:00 /TN "TounBot Data Refresh" /TR "\"%~dp0.python-embed\python.exe\" \"%~dp0scheduled_refresh.py\""
if errorlevel 1 pause

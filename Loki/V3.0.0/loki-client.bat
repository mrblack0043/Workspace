@echo off
REM Loki V3.1.0 Client CLI Launcher for Windows
REM Enhanced bot management interface

echo Starting Loki V3.1.0 Client CLI...
python loki_client_cli.py %*

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Error starting client CLI. Please check:
    echo 1. Python is installed and in PATH
    echo 2. Dependencies are installed: pip install -r requirements.txt
    echo 3. You're running from the correct directory
    pause
)
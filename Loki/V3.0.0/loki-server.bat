@echo off
REM Loki V3.1.0 Server CLI Launcher for Windows
REM Enhanced administrative interface

echo Starting Loki V3.1.0 Server CLI...
python loki_server_cli.py %*

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Error starting server CLI. Please check:
    echo 1. Python is installed and in PATH
    echo 2. Dependencies are installed: pip install -r requirements.txt
    echo 3. You're running from the correct directory
    pause
)
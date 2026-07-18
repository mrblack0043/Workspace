@echo off
title Loki Mobile Command Center - Startup
color 0A

echo.
echo ================================
echo  🔥 LOKI MOBILE COMMAND CENTER 
echo ================================
echo.
echo Starting enhanced Loki bot with mobile interface...
echo.
echo Available interfaces:
echo  💻 Desktop: http://localhost:5000
echo  📱 Mobile:  http://localhost:5000/mobile
echo.
echo Installing dependencies if needed...
pip install -r requirements.txt >nul 2>&1

echo.
echo 🚀 Launching Loki...
python web_interface.py

pause
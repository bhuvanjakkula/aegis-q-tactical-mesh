@echo off
title Aegis-Q Tactical C2 Console
cd /d "%~dp0"
echo Starting Aegis-Q Tactical Command-and-Control Server...
start "" http://localhost:8088
python c2_server.py
pause

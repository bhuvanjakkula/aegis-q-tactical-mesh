@echo off
cd /d "%~dp0"
python live_demo.py
if errorlevel 1 pause

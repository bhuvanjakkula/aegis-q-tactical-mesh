@echo off
cd /d "%~dp0"
python app.py --vault second-vault.sqlite3 --exchange
if errorlevel 1 pause

@echo off
chcp 65001 >nul
cd /d "%~dp0"
python dictate.py
echo.
echo dictate finished - close this window
pause

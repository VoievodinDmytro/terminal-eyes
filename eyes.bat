@echo off
chcp 65001 >nul
mode con: cols=130 lines=42
python -X utf8 "%~dp0modes.py" %*
if errorlevel 1 pause

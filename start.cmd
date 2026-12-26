@echo off
python -I -X utf8 "%~dp0chat.py"
if errorlevel 1 pause

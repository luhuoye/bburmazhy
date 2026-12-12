@echo off
chcp 65001 >nul
cd /d "%~dp0\.."
call .venv\Scripts\activate.bat
pyinstaller --noconfirm --clean --windowed --name bburmazhy --paths windows windows\main.py
pause

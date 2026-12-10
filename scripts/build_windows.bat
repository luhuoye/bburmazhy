@echo off
chcp 65001 >nul
python -m pip install --upgrade pip
python -m pip install -r requirements-windows.txt
python scripts\generate_yi_dict.py
pyinstaller --noconfirm --clean --windowed --name bburmazhy --add-data "dicts;dicts" main.py
echo.
echo 打包完成，请检查 dist\bburmazhy
pause

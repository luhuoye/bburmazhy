@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo [1/4] 检查虚拟环境与依赖...
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller

echo [2/4] 生成凉山规范彝文字典 (dicts\yi_dict.txt)...
python dicts\build_yi_dict.py

echo [3/4] 运行单元测试...
pytest -q

echo [4/4] 使用 PyInstaller 打包生成 dist\bburmazhy\bburmazhy.exe ...
pyinstaller --noconfirm --clean bburmazhy.spec

if exist "dist\bburmazhy\bburmazhy.exe" (
    echo 打包成功！可执行文件位置: dist\bburmazhy\bburmazhy.exe
) else (
    echo 打包失败，请检查上方输出日志。
    exit /b 1
)

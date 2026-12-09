@echo off
chcp 65001 >nul
py -3.11 -m venv .venv
if errorlevel 1 (
  echo 未找到 Python 3.11，请先安装 Python 3.11 64位并勾选 Add Python to PATH。
  pause
  exit /b 1
)
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
  echo 依赖安装失败，请检查网络或 Python 环境。
  pause
  exit /b 1
)
echo 安装完成。双击 run.bat 启动软件。
pause

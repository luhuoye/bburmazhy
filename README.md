# bburmazhy v1.0.1（仅限非商用）

- **软件名称**：`bburmazhy`
- **版本**：`1.0.1`
- **软件图标**：`assets/A35D_ꍝ_001_1796952588078.png`
- **使用许可**：**仅允许非商用使用（CC BY-NC 4.0）**，严禁任何商业用途。

## GitHub 云端构建 Windows 软件

推送到 GitHub 后，`.github/workflows/build-windows.yml` 将在 `windows-latest` 上运行单元测试并使用 PyInstaller 打包生成 Windows 可执行程序（内置 Python 运行时与依赖），并上传构建产物（Artifact）。

## 本地运行与打包命令

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python pipeline_cli.py build-dict --out dicts/yi_dict.txt
pyinstaller --noconfirm --onefile --windowed --icon "assets/A35D_ꍝ_001_1796952588078.ico" --add-data "assets/A35D_ꍝ_001_1796952588078.png;assets" --name bburmazhy_v1.0.1 main_gui.py
```

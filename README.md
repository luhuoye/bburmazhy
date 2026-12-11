# bburmazhy v1.0.2（凉山彝文识别与《彝汉大词典》提取管线）

- **软件名称**：`bburmazhy`
- **当前版本**：`1.0.2`
- **运行平台**：Windows 10 / 11（Python 3.10+，全程本地离线运行）

## 1. Windows 安装（含内嵌 Python / 独立打包）

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

如需打包为 Windows 独立可执行程序（内置 Python 运行时与依赖）：

```powershell
pyinstaller --noconfirm --onefile --windowed --name bburmazhy_v1.0.2 main_gui.py
```

## 2. 放入 PDF / 图片并运行流水线

```powershell
# 生成 1165 凉山彝文字典（U+A000-A48C + U+A490-A4CF）
python pipeline_cli.py build-dict --out dicts/yi_dict.txt

# 放入《彝汉大词典》PDF 或 PNG/JPG/TIF 图像并执行识别与合并
python pipeline_cli.py run --input path\to\yihan_dict.pdf --out-dir output_v102 --dpi 300 --dilate 2 --mask-method hybrid
```

## 3. 打开 PySide6 人工审核界面

```powershell
python pipeline_cli.py review --work-dir output_v102
```

## 4. 导出 CSV 与可检索双层 PDF

```powershell
python pipeline_cli.py export --work-dir output_v102
```

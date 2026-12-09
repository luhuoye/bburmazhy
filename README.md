# bburmazhy — YiHanDictCropOCR

Windows 10/11 本地彝汉词典 PDF 处理工具。此版本提供可运行的开发基础：PDF 导入与渲染、页面预览、鼠标裁剪并以彝文命名、模板库登记、图像模板候选匹配、审核框坐标掩膜、Tesseract 中文/英文 OCR、字符分类、基础坐标合并和单元测试。

> 重要：模板匹配输出的是候选，不代表已经训练出通用凉山彝文 OCR。必须由人工审核。双栏复杂版面、精细单字分割、最终合并审核 GUI、可检索 PDF 导出和大规模性能优化仍需后续迭代。

## 安装
1. Windows 10/11 安装 Python 3.11（建议 64 位）。
2. 解压 ZIP。
3. 双击 `install.bat`。
4. 安装完成后双击 `run.bat`。

也可以在 PowerShell 执行：
```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## 基本使用
1. 点击“打开 PDF”选择扫描版 PDF。
2. 使用上一页、下一页浏览页面。
3. 在页面上按住鼠标左键拖动，框选一个彝文字符。
4. 输入对应凉山彝文，保存后图片写入 `crops/yi/`，模板信息写入 SQLite。
5. 模板识别可通过 `core.yi_recognizer.match_templates()` 调用。
6. 只有人工确认的彝文框才应传给 `core.mask_builder.build_masked_page()`。
7. 安装 Tesseract 并配置 `chi_sim`、`eng` 语言包后，可调用 `core.zh_en_recognizer.recognize()`。

## Tesseract
请从 Tesseract OCR 官方项目安装 Windows 版本，并确认 `chi_sim`、`eng` 已安装。若程序找不到 Tesseract，可在代码调用 `recognize(..., tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe")` 时传入可执行文件路径。

## 测试
```powershell
.venv\Scripts\activate
pytest -q
```

## GitHub
新建仓库后提交本目录文件即可。不要提交个人 PDF、扫描页面、数据库、裁剪数据或大型模型。

## 许可注意
本项目当前使用 PyMuPDF。PyMuPDF 的许可通常为 AGPL 或商业许可，发布、分发及闭源使用前请自行核实并满足适用许可要求。本仓库的 MIT LICENSE 不会覆盖第三方依赖的许可证。

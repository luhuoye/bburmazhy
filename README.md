# bburmazhy — YiHanDictCropOCR

《彝汉大词典》凉山彝文裁图、样本库与OCR处理工具。支持Windows 10/11，本地处理。

## 当前版本范围

本仓库提供可运行的桌面基础程序和图像/数据处理模块：
- PDF按300 DPI渲染为PNG并保存页面元数据；
- 导入PNG/JPG/TIF/BMP；
- 初始化1165个主体字符及64个部首辅助字符；
- SQLite样本管理；
- 单字裁剪保存接口；
- 坐标级彝文掩膜；
- 中英文OCR接口（依赖本机Tesseract及chi_sim语言包）；
- 字符级语种拆分、按坐标合并、CSV/JSON导出；
- 训练标签准备和数据增强。

**识别边界说明：** 仓库不包含现成凉山彝文识别模型，也不把通用中文OCR冒充彝文OCR。`YiRecognizer` 与训练入口明确标记为待接入自训练模型。版面投影和连通域分割是传统算法基线，复杂页面需要人工校正或接入检测模型。

## 环境安装

建议Python 3.10或3.11（64位）。

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements-windows.txt
python scripts\generate_yi_dict.py
python main.py
```

## 使用

1. 启动 `python main.py`。
2. 点击“导入PDF”，选择扫描版《彝汉大词典》。
3. 设置DPI（默认300），程序把页面渲染到 `data/rendered/`。
4. 也可以点击“导入图片”导入PNG/JPG/TIF。
5. 字符库自动写入 `data/database/bburmazhy.sqlite3`。
6. 裁剪图片按 `字符_U码位/字符_000001.png` 归档，避免同字符图片覆盖。
7. 经人工审核的样本才可导出训练标签。

## Tesseract中文/英文补识别

安装Tesseract OCR，并安装 `chi_sim`、`eng` 语言数据。程序调用 `core.zh_en_recognizer.recognize_zh_en()`。如未加入PATH，可传入tesseract.exe完整路径。

彝文区域必须先由审核后的bbox建立掩膜，再调用中文OCR。

## 命令行数据准备

```powershell
python scripts\generate_yi_dict.py
python train\prepare_dataset.py
```

## 样本目录

```text
data/crops/yi/<彝文>_U<码位>/<彝文>_000001.png
```

Unicode字符直接作为文件名可能受到Windows文件系统限制或输入法影响，因此目录同时包含U+码位以确保唯一性。

## GitHub提交

用户PDF、原始扫描图、数据库、训练权重不应提交到公开仓库。`.gitignore`已默认排除这些数据。

## 训练说明

1. 先人工收集并审核真实样本；
2. 按来源/书页划分训练、验证、测试集，避免同一页相似裁图泄漏到测试集；
3. 使用审核样本生成标签；
4. 选择固定版本的PaddleOCR识别训练配置，配置仅含目标彝文字符的字典；
5. 训练后在独立测试集报告字符准确率、混淆矩阵和每字符召回率；
6. 把训练好的模型放入 `models/custom_yi/` 并实现 `YiRecognizer` 推理适配器。

## 已知限制与改进方向

- 连通域可能把粘连字合并，或把一个字拆成多个区域；提供人工框选/调整。
- 双栏词典需要先做版面分栏，再按栏内阅读顺序处理。
- `v` 等拉丁字母与彝文形近，必须依靠彝文bbox审核和坐标掩膜。
- `lang_split` 的子token bbox目前按字符数估算，不是OCR引擎提供的逐字符坐标；需要在精细排版导出前校准。
- 隐藏文本PDF需要根据实际字体与页面坐标校验；缺少字体时应嵌入支持彝文的字体。
- 300 DPI可作为默认值；模糊原稿可提高到400/600 DPI，但会增加内存和处理时间。

## 许可

本项目代码采用MIT许可证。OCR引擎、字体、模型及Tesseract语言包各自遵循其原始许可。

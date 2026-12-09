# bburmazhy (YiHanDictCropOCR)

面向《彝汉大词典(ꆀꉷꅇꍝꀋꃀ) 何耀军》扫描 PDF 的高准确率局部裁图识别与多语种坐标合并 Windows 桌面工具。

## 核心流水线
1. **PDF 渲染与分栏行检测 (`pdf_render.py`, `layout_det.py`)**：300 DPI 渲染原页，支持双栏词典版面排序（先左栏后右栏，栏内按 Y 聚类 `line_id`）。
2. **彝文裁图命名与基于裁图的优先识别 (`yi_recognizer.py`, `crop_namer.py`)**：提取彝文候选框裁图保存至 `crops/yi/`，独立加载凉山规范彝文字典 (`U+A000–A48C`, `U+A490–A4CF`) 读图识别，识别后自动按彝文重命名图片（低置信度标 `unknown`），并支持复用已审核词条缓存提升同文档准确率。
3. **PySide6 人工审核与断点续审 (`reviewer_ui.py`)**：左侧原页框选定位，右侧裁图与候选编辑，`score < 0.85` 高亮提示；确认后自动重命名图片并写入 SQLite 断点记录。
4. **坐标级背景掩膜 (`mask_builder.py`)**：基于审核后的彝文 `bbox_px` 外扩安全边距，取框周缘背景中位数或 `cv2.inpaint` 填充，生成 `masked_page.png`。
5. **中英数补识别与语种拆分 (`zh_en_recognizer.py`, `lang_split.py`, `merger.py`)**：使用 `Tesseract (chi_sim+eng)` 或 `PaddleOCR` 识别掩膜图，字符级拆分为 `zh` / `en` / `num` 子 token，在行内按 `x0` 升序与彝文合并。
6. **多格式导出 (`exporter.py`)**：输出结构化 CSV、带不可见文本层 (`render_mode=3`) 的双层可检索 PDF，以及质检报告。

## Windows 快速安装与使用

### 1. 环境准备
- Windows 10 / 11，Python 3.10+
- 安装 Tesseract OCR（勾选中文简体 `chi_sim` 与英文 `eng` 语言包）并加入系统 `PATH`（若使用 RapidOCR/PaddleOCR 后端可免装 Tesseract）。

```powershell
git clone https://github.com/your-username/YiHanDictCropOCR.git
cd YiHanDictCropOCR
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. 生成凉山规范彝文字典
```powershell
python dicts/build_yi_dict.py
```

### 3. 运行处理流水线
将待处理 PDF 放入 `input/` 目录（例如 `input/yihan_dict.pdf`），执行一键流水线或分步命令：
```powershell
# 步骤1：渲染 PDF + 版面检测 + 彝文裁图识别
python main.py prepare --pdf input/yihan_dict.pdf --workdir workspace/dict_run

# 步骤2：启动 PySide6 人工审核界面（支持随时关闭、断点续审）
python main.py review --workdir workspace/dict_run

# 步骤3：坐标掩膜 + 中英数补识别 + 按坐标合并 + 导出 CSV/双层PDF/报告
python main.py finalize --workdir workspace/dict_run
```

## 同文档高准确率与微调闭环
- **同书缓存复用**：同版扫描词典字体、字号一致，审核确认后的裁图特征与结果存入缓存，后续同类高频音节优先匹配。
- **彝文模型微调**：人工审核完成后，`crops/yi/` 下已按真实彝文命名（如 `page0001_line03_token01_ꆈꌠ.png`），可直接运行 `python scripts/export_finetune_dataset.py` 生成 PaddleOCR 训练集微调彝文识别头；英文仅含词性缩写（`n.`、`v.`、`adj.` 等），通用 `eng`/`ch` 字典已足够，无需重训。

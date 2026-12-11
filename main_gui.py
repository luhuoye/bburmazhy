# -*- coding: utf-8 -*-
"""bburmazhy v1.0.2 主界面：1165 凉山彝文字库多样本管理 + PDF/图片裁剪与双路识别。"""
import json
import sys
from pathlib import Path
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QListWidget, QListWidgetItem, QLineEdit, QPushButton, QLabel,
    QFileDialog, QTextEdit, QMessageBox, QGroupBox
)
from core.yi_chars import get_1165_yi_characters
from pipeline_cli import run_pipeline, APP_NAME, APP_VERSION


class BburmazhyMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION} - 凉山彝文识别与 1165 字库样本管理")
        self.resize(1120, 720)
        _ico = Path(__file__).resolve().parent / "assets" / "A35D_ꍝ_001_1796952588078.png"
        if _ico.exists():
            self.setWindowIcon(QIcon(str(_ico)))

        self.base_dir = Path(__file__).resolve().parent
        self.samples_root = self.base_dir / "dataset_1165"
        self.samples_root.mkdir(parents=True, exist_ok=True)
        self.all_chars = get_1165_yi_characters()
        self.current_char = self.all_chars[0]

        self._init_ui()
        self._load_char_list(self.all_chars)
        self._refresh_char_samples()

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        left = QVBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索 1165 彝文字 / Unicode(如 A071) / 序号(1~1165)...")
        self.search_input.textChanged.connect(self._on_search)
        left.addWidget(self.search_input)

        self.char_list = QListWidget()
        self.char_list.setFont(QFont("Microsoft Yi Baiti", 15))
        self.char_list.currentRowChanged.connect(self._on_char_changed)
        left.addWidget(self.char_list)
        main_layout.addLayout(left, 2)

        right = QVBoxLayout()
        char_box = QGroupBox("当前凉山彝文字样本集（支持多张样本图提高识别率）")
        char_lay = QVBoxLayout(char_box)
        self.cur_char_label = QLabel("当前字: ꀀ (U+A000) | 样本数: 0")
        self.cur_char_label.setFont(QFont("Microsoft YaHei", 13, QFont.Weight.Bold))
        char_lay.addWidget(self.cur_char_label)

        btn_add_samples = QPushButton("为当前彝文字添加多张样本图（自动命名为该彝文字）")
        btn_add_samples.clicked.connect(self._add_samples_for_current_char)
        char_lay.addWidget(btn_add_samples)

        self.sample_list = QListWidget()
        char_lay.addWidget(self.sample_list)
        right.addWidget(char_box, 2)

        pipe_box = QGroupBox("凉山彝文 PDF / 图片裁剪与双路识别流水线")
        pipe_lay = QVBoxLayout(pipe_box)

        self.file_input = QLineEdit()
        self.file_input.setPlaceholderText("选择《彝汉大词典》PDF 或 PNG/JPG/TIF 图像...")
        btn_browse = QButton("选择 PDF / 图片") if False else QPushButton("选择 PDF / 图片")
        btn_browse.clicked.connect(self._browse_file)

        row_f = QHBoxLayout()
        row_f.addWidget(self.file_input)
        row_f.addWidget(btn_browse)
        pipe_lay.addLayout(row_f)

        btn_run_crop_char = QPushButton("裁剪当前选中彝文字样本（按当前彝文字命名）")
        btn_run_crop_char.clicked.connect(self._crop_current_char_from_source)
        pipe_lay.addWidget(btn_run_crop_char)

        btn_run_all = QPushButton("运行完整识别流水线（彝文裁图 + 坐标掩膜 + 中英数合并 + 导出）")
        btn_run_all.setStyleSheet("background-color: #2E7D32; color: white; font-weight: bold; padding: 8px;")
        btn_run_all.clicked.connect(self._run_full_pipeline)
        pipe_lay.addWidget(btn_run_all)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        pipe_lay.addWidget(self.log_box, 1)

        right.addWidget(pipe_box, 3)
        main_layout.addLayout(right, 4)

    def _load_char_list(self, items):
        self.char_list.clear()
        for it in items:
            lw = QListWidgetItem(f"{it['index']:04d}. {it['char']}  [{it['code']}] {it['name']}")
            lw.setData(Qt.ItemDataRole.UserRole, it)
            self.char_list.addItem(lw)
        if items:
            self.char_list.setCurrentRow(0)

    def _on_search(self, kw: str):
        q = kw.strip().upper()
        if not q:
            self._load_char_list(self.all_chars)
            return
        if q.isdigit():
            idx = int(q)
            if 1 <= idx <= len(self.all_chars):
                self._load_char_list([self.all_chars[idx - 1]])
                return
        clean_hex = q.removeprefix("U+")
        matched = [
            c for c in self.all_chars
            if q in c["char"] or clean_hex in c["hex"] or q in c["name"]
        ]
        self._load_char_list(matched)

    def _on_char_changed(self, row: int):
        if row < 0:
            return
        data = self.char_list.item(row).data(Qt.ItemDataRole.UserRole)
        if data:
            self.current_char = data
            self._refresh_char_samples()

    def _char_dir(self) -> Path:
        ch = self.current_char["char"]
        d = self.samples_root / ch
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _refresh_char_samples(self):
        ch = self.current_char["char"]
        code = self.current_char["code"]
        cdir = self._char_dir()
        files = sorted([f for f in cdir.iterdir() if f.is_file() and f.suffix.lower() in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}])
        self.cur_char_label.setText(f"当前字: {ch} ({code}) | 已存样本: {len(files)} 张")
        self.sample_list.clear()
        for f in files:
            self.sample_list.addItem(f.name)

    def _add_samples_for_current_char(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "选择样本图片", "", "Images (*.png *.jpg *.jpeg *.tif *.tiff)"
        )
        if not paths:
            return
        ch = self.current_char["char"]
        cdir = self._char_dir()
        existing = len(list(cdir.glob("*.png"))) + len(list(cdir.glob("*.jpg")))
        for idx, p_str in enumerate(paths, start=existing + 1):
            src = Path(p_str)
            dst = cdir / f"{ch}_{idx:03d}{src.suffix.lower()}"
            dst.write_bytes(src.read_bytes())
        self._refresh_char_samples()
        self.log_box.append(f"已为彝文字 [{ch}] 添加 {len(paths)} 张样本图。")

    def _browse_file(self):
        p, _ = QFileDialog.getOpenFileName(
            self, "选择 PDF 或图片", "", "PDF & Images (*.pdf *.png *.jpg *.jpeg *.tif *.tiff)"
        )
        if p:
            self.file_input.setText(p)

    def _crop_current_char_from_source(self):
        src_path = self.file_input.text().strip()
        if not src_path:
            QMessageBox.warning(self, "提示", "请先选择 PDF 或图片文件！")
            return
        ch = self.current_char["char"]
        res = run_pipeline(
            src_path,
            work_dir=self.base_dir / "output_v101",
            crop_single_chars_label=ch,
        )
        self.log_box.append(f"已完成单字 [{ch}] 裁剪：
{json.dumps(res, ensure_ascii=False, indent=2)}")
        self._refresh_char_samples()

    def _run_full_pipeline(self):
        src_path = self.file_input.text().strip()
        if not src_path:
            QMessageBox.warning(self, "提示", "请先选择 PDF 或图片文件！")
            return
        res = run_pipeline(src_path, work_dir=self.base_dir / "output_v101")
        self.log_box.append(f"流水线执行完成：
{json.dumps(res, ensure_ascii=False, indent=2)}")


def main():
    app = QApplication(sys.argv)
    win = BburmazhyMainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

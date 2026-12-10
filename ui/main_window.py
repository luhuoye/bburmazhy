"""bburmazhy 主窗口：导入、渲染、查看页面和建立字符库。"""
from pathlib import Path
import cv2
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QMessageBox, QListWidget, QSplitter, QSpinBox, QComboBox
)
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import Qt
from core.pdf_render import render_pdf
from dataset.character_manager import initialize_library
from ui.crop_dialog import CropDialog

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("bburmazhy — 彝汉大词典凉山彝文工具")
        self.resize(1180, 760)
        self.current_image = None
        self.current_path = None
        self.pages = []
        self.db, self.characters, self.radicals = initialize_library()
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        toolbar = QHBoxLayout()
        self.dpi = QSpinBox(); self.dpi.setRange(150, 600); self.dpi.setValue(300)
        self.dpi.setSuffix(" DPI")
        self.mode = QComboBox(); self.mode.addItems(["主体1165字", "辅助部首64字"])
        for label, callback in [
            ("导入PDF", self.import_pdf), ("导入图片", self.import_image),
            ("打开渲染页", self.open_rendered), ("按坐标裁剪单字", self.crop_current),
            ("初始化字符库", self.seed_library),
        ]:
            btn = QPushButton(label); btn.clicked.connect(callback); toolbar.addWidget(btn)
        toolbar.addWidget(QLabel("渲染精度：")); toolbar.addWidget(self.dpi)
        toolbar.addWidget(self.mode)
        layout.addLayout(toolbar)
        splitter = QSplitter()
        self.page_list = QListWidget()
        self.page_list.currentRowChanged.connect(self.show_page)
        self.preview = QLabel("导入PDF或图片开始使用")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(500, 400)
        self.preview.setStyleSheet("background:#252525;color:white;")
        splitter.addWidget(self.page_list); splitter.addWidget(self.preview)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter)
        self.statusBar().showMessage(f"字符库已初始化：{len(self.characters)}个主体字符，{len(self.radicals)}个辅助部首")

    def seed_library(self):
        self.db.seed_characters(self.characters, self.radicals)
        QMessageBox.information(self, "完成", "1165个主体字符及64个辅助部首已写入本地数据库。")

    def import_pdf(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择PDF", "", "PDF文件 (*.pdf)")
        if not path: return
        try:
            self.pages = render_pdf(path, "data/rendered", self.dpi.value())
            self.page_list.clear()
            for p in self.pages: self.page_list.addItem(f"第{p['page']}页 — {Path(p['image']).name}")
            if self.pages: self.page_list.setCurrentRow(0)
            self.statusBar().showMessage(f"已渲染 {len(self.pages)} 页")
        except Exception as exc:
            QMessageBox.critical(self, "PDF导入失败", str(exc))

    def import_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "", "图片 (*.png *.jpg *.jpeg *.tif *.tiff *.bmp)")
        if not path: return
        self.current_path = path
        self.current_image = cv2.imread(path)
        if self.current_image is None:
            QMessageBox.critical(self, "错误", "无法读取图片")
            return
        self.show_cv_image(self.current_image)
        self.statusBar().showMessage(path)

    def open_rendered(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择渲染页面", "data/rendered", "PNG (*.png)")
        if path:
            self.current_path = path
            self.current_image = cv2.imread(path)
            self.show_cv_image(self.current_image)

    def show_page(self, row):
        if row < 0 or row >= len(self.pages): return
        self.current_path = self.pages[row]["image"]
        self.current_image = cv2.imread(self.current_path)
        self.show_cv_image(self.current_image)


    def crop_current(self):
        if self.current_image is None:
            QMessageBox.warning(self, "提示", "请先导入图片或打开PDF渲染页。")
            return
        dialog = CropDialog(self.current_image, self.current_path, self)
        if dialog.exec():
            self.statusBar().showMessage(f"已保存样本：{dialog.saved_path}")

    def show_cv_image(self, image):
        if image is None: return
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch*w, QImage.Format_RGB888).copy()
        pix = QPixmap.fromImage(qimg)
        self.preview.setPixmap(pix.scaled(self.preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def closeEvent(self, event):
        self.db.close()
        super().closeEvent(event)

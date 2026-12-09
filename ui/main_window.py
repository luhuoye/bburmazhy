from pathlib import Path
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFileDialog, QMessageBox, QInputDialog, QSpinBox, QStatusBar)
from core.pdf_render import pdf_info, render_page
from core.crop_namer import save_named_crop
from core.template_manager import TemplateManager
from ui.pdf_canvas import PdfCanvas

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("bburmazhy - 彝汉大词典识别工具")
        self.resize(1200, 850)
        self.pdf_path = None
        self.page_index = 0
        self.page_count = 0
        self.project_dir = Path("projects/session")
        self.project_dir.mkdir(parents=True, exist_ok=True)
        self.crop_dir = Path("crops/yi")
        self.templates = TemplateManager("projects/bburmazhy.sqlite")
        self.canvas = PdfCanvas()
        self.canvas.cropSelected.connect(self.crop_selected)
        central = QWidget()
        layout = QVBoxLayout(central)
        toolbar = QHBoxLayout()
        self.open_btn = QPushButton("打开 PDF")
        self.prev_btn = QPushButton("上一页")
        self.next_btn = QPushButton("下一页")
        self.page_label = QLabel("尚未打开 PDF")
        self.dpi_box = QSpinBox(); self.dpi_box.setRange(100, 600); self.dpi_box.setValue(300)
        for widget in (self.open_btn, self.prev_btn, self.next_btn, QLabel("渲染 DPI"), self.dpi_box, self.page_label):
            toolbar.addWidget(widget)
        layout.addLayout(toolbar)
        layout.addWidget(self.canvas, 1)
        hint = QLabel("操作：在页面上按住鼠标左键拖动，框选一个彝文字符；松开后输入对应彝文字符并保存。")
        hint.setWordWrap(True); layout.addWidget(hint)
        self.setCentralWidget(central); self.setStatusBar(QStatusBar())
        self.open_btn.clicked.connect(self.open_pdf)
        self.prev_btn.clicked.connect(lambda: self.change_page(-1))
        self.next_btn.clicked.connect(lambda: self.change_page(1))

    def open_pdf(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择扫描版 PDF", "", "PDF 文件 (*.pdf)")
        if not path: return
        try:
            info = pdf_info(path)
            self.pdf_path = Path(path); self.page_count = info["page_count"]; self.page_index = 0
            self.show_page()
        except Exception as exc:
            QMessageBox.critical(self, "打开失败", str(exc))

    def show_page(self):
        if not self.pdf_path: return
        target = self.project_dir / f"page_{self.page_index+1:05d}.png"
        try:
            render_page(self.pdf_path, self.page_index, target, self.dpi_box.value())
            self.canvas.set_image(target)
            self.page_label.setText(f"第 {self.page_index+1}/{self.page_count} 页")
            self.setWindowTitle(f"bburmazhy - {self.pdf_path.name}")
        except Exception as exc:
            QMessageBox.critical(self, "页面渲染失败", str(exc))

    def change_page(self, delta):
        if not self.pdf_path: return
        new_index = self.page_index + delta
        if 0 <= new_index < self.page_count:
            self.page_index = new_index
            self.show_page()

    def crop_selected(self, x0, y0, x1, y1):
        page_image = self.project_dir / f"page_{self.page_index+1:05d}.png"
        character, ok = QInputDialog.getText(self, "彝文裁剪命名", "请输入该图片对应的凉山彝文字符：")
        if not ok or not character.strip(): return
        try:
            path = save_named_crop(page_image, [x0,y0,x1,y1], character.strip(), self.crop_dir)
            self.templates.add(character.strip(), path)
            self.statusBar().showMessage(f"已保存模板：{path}", 6000)
        except Exception as exc:
            QMessageBox.critical(self, "裁剪失败", str(exc))

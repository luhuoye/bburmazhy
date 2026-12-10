"""审核窗口基础组件：人工选择标签后登记样本。"""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox
from dataset.sample_manager import add_sample_file

class ReviewerWidget(QWidget):
    def __init__(self, crop_path, parent=None):
        super().__init__(parent)
        self.crop_path = crop_path
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"待审核图片：{crop_path}"))
        self.label = QLineEdit()
        self.label.setMaxLength(1)
        self.label.setPlaceholderText("输入一个正确的凉山彝文字符")
        layout.addWidget(self.label)
        save = QPushButton("确认标签并加入样本库")
        save.clicked.connect(self.save)
        layout.addWidget(save)

    def save(self):
        character = self.label.text()
        if not character:
            QMessageBox.warning(self, "提示", "请先输入字符")
            return
        try:
            target = add_sample_file(self.crop_path, character)
            QMessageBox.information(self, "已保存", str(target))
        except Exception as exc:
            QMessageBox.critical(self, "保存失败", str(exc))

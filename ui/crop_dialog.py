"""按像素坐标裁剪并指定凉山彝文标签。"""
from PySide6.QtWidgets import (QDialog, QFormLayout, QSpinBox, QLineEdit,
                               QDialogButtonBox, QMessageBox)
from core.crop_namer import save_crop
from core.database import Database
import json

class CropDialog(QDialog):
    def __init__(self, image, source_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("单字裁剪与标注")
        self.image = image
        self.source_path = source_path
        h, w = image.shape[:2]
        form = QFormLayout(self)
        self.coords = []
        defaults = [(0, w), (0, h), (1, w), (1, h)]
        for name, (value, maximum) in zip(("左上角 X0", "左上角 Y0", "右下角 X1", "右下角 Y1"), defaults):
            spin = QSpinBox(); spin.setRange(0, max(1, maximum)); spin.setValue(value)
            self.coords.append(spin); form.addRow(name, spin)
        self.character = QLineEdit(); self.character.setMaxLength(1)
        self.character.setPlaceholderText("输入一个凉山彝文字符")
        form.addRow("字符标签", self.character)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.save); buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        self.saved_path = None

    def save(self):
        ch = self.character.text().strip()
        box = [x.value() for x in self.coords]
        if len(ch) != 1 or not (box[2] > box[0] and box[3] > box[1]):
            QMessageBox.warning(self, "输入错误", "请填写一个字符，并确保裁剪框宽高大于0。")
            return
        try:
            self.saved_path = save_crop(self.image, box, ch)
            db = Database(); db.add_sample(ch, self.saved_path, self.source_path,
                                             bbox_json=json.dumps(box), reviewed=True)
            db.close()
            self.accept()
        except Exception as exc:
            QMessageBox.critical(self, "保存失败", str(exc))

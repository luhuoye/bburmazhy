# -*- coding: utf-8 -*-
"""阶段D：PySide6 人工审核彝文界面（左原页+框，右裁图+Top3候选+人工框，SQLite 断点续审）。"""
import json
import sqlite3
import sys
from pathlib import Path
from typing import List, Dict, Any

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPixmap, QPen, QColor, QPainter
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QPushButton, QLineEdit, QListWidget, QListWidgetItem,
    QGraphicsView, QGraphicsScene, QGraphicsRectItem, QMessageBox
)
from core.crop_namer import rename_crop_on_review


class ReviewStore:
    """SQLite 断点续审记录存储。"""

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS reviewed_tokens (
                    token_key TEXT PRIMARY KEY,
                    yi_text TEXT NOT NULL,
                    bbox_json TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def save_review(self, token_key: str, yi_text: str, bbox_px: List[int]):
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                """
                INSERT INTO reviewed_tokens (token_key, yi_text, bbox_json, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(token_key) DO UPDATE SET
                    yi_text = excluded.yi_text,
                    bbox_json = excluded.bbox_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (token_key, yi_text, json.dumps(bbox_px)),
            )
            conn.commit()

    def load_all(self) -> Dict[str, Dict[str, Any]]:
        res: Dict[str, Dict[str, Any]] = {}
        with sqlite3.connect(str(self.db_path)) as conn:
            for key, ytxt, bjson in conn.execute("SELECT token_key, yi_text, bbox_json FROM reviewed_tokens"):
                res[key] = {"yi_text": ytxt, "bbox_px": json.loads(bjson)}
        return res


class PageCanvasView(QGraphicsView):
    """左侧原页画布，高亮当前彝文 bbox；低置信度标红。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)

    def show_page_with_box(self, image_path: str, bbox_px: List[int], is_low_conf: bool):
        self._scene.clear()
        p = Path(image_path)
        if not p.exists():
            return
        pix = QPixmap(str(p))
        self._scene.addPixmap(pix)
        if bbox_px and len(bbox_px) == 4:
            x0, y0, x1, y1 = bbox_px
            pen_color = QColor("#E53935") if is_low_conf else QColor("#1E88E5")
            pen = QPen(pen_color, 4.0)
            rect_item = QGraphicsRectItem(QRectF(x0, y0, max(1, x1 - x0), max(1, y1 - y0)))
            rect_item.setPen(pen)
            self._scene.addItem(rect_item)
            self.fitInView(rect_item.rect().adjusted(-120, -120, 120, 120), Qt.AspectRatioMode.KeepAspectRatio)


class YiReviewerWindow(QMainWindow):
    """彝文人工审核主窗口（bburmazhy v1.0.2）。"""

    def __init__(
        self,
        tokens: List[Dict[str, Any]],
        page_images: Dict[int, str],
        crops_yi_dir: str | Path,
        tokens_json_path: str | Path,
        db_path: str | Path,
        low_conf_threshold: float = 0.85,
    ):
        super().__init__()
        self.setWindowTitle("bburmazhy v1.0.2 - 凉山彝文人工审核器")
        self.resize(1200, 760)

        self.tokens = tokens
        self.page_images = page_images
        self.crops_yi_dir = Path(crops_yi_dir)
        self.tokens_json_path = Path(tokens_json_path)
        self.threshold = low_conf_threshold
        self.store = ReviewStore(db_path)

        saved = self.store.load_all()
        for t in self.tokens:
            k = f"p{t['page']}_{t['line_id']}_{t['token_id']}"
            if k in saved:
                t["yi_text"] = saved[k]["yi_text"]
                t["bbox_px"] = saved[k]["bbox_px"]

        self._init_ui()
        self._populate_list()
        if self.tokens:
            self.token_list.setCurrentRow(0)

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)

        left_box = QVBoxLayout()
        self.page_view = PageCanvasView(self)
        left_box.addWidget(self.page_view, 3)

        self.token_list = QListWidget()
        self.token_list.currentRowChanged.connect(self._on_row_changed)
        left_box.addWidget(self.token_list, 1)
        layout.addLayout(left_box, 3)

        right_box = QVBoxLayout()
        self.info_label = QLabel("审核信息")
        right_box.addWidget(self.info_label)

        self.crop_preview = QLabel("裁图预览")
        self.crop_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.crop_preview.setMinimumHeight(180)
        self.crop_preview.setStyleSheet("border: 1px solid #BDBDBD; background: #FAFAFA;")
        right_box.addWidget(self.crop_preview)

        right_box.addWidget(QLabel("彝文候选 Top3（点击填入）："))
        cand_row = QHBoxLayout()
        self.cand_buttons: List[QPushButton] = []
        for idx in range(3):
            btn = QPushButton(f"候选 {idx + 1}")
            btn.clicked.connect(lambda _, b=btn: self.yi_edit.setText(b.text()))
            cand_row.addWidget(btn)
            self.cand_buttons.append(btn)
        right_box.addLayout(cand_row)

        right_box.addWidget(QLabel("确认/修改彝文字符："))
        self.yi_edit = QLineEdit()
        right_box.addWidget(self.yi_edit)

        right_box.addWidget(QLabel("人工框坐标 [x0, y0, x1, y1]："))
        self.bbox_edit = QLineEdit()
        right_box.addWidget(self.bbox_edit)

        btn_save = QPushButton("保存当前审核并写回 JSON/裁图")
        btn_save.setStyleSheet("background-color: #1976D2; color: white; font-weight: bold; padding: 8px;")
        btn_save.clicked.connect(self._on_save_current)
        right_box.addWidget(btn_save)

        btn_next = QPushButton("下一条 →")
        btn_next.clicked.connect(self._on_next)
        right_box.addWidget(btn_next)

        right_box.addStretch()
        layout.addLayout(right_box, 2)

    def _populate_list(self):
        self.token_list.clear()
        for tok in self.tokens:
            sc = float(tok.get("score", 0.0))
            is_low = sc < self.threshold or tok.get("yi_text") == "unknown"
            tag = "[必审]" if is_low else "[已审/高分]"
            item = QListWidgetItem(
                f"{tag} P{tok['page']} {tok['line_id']} {tok['token_id']} -> {tok.get('yi_text','unknown')} ({sc:.2f})"
            )
            if is_low:
                item.setForeground(QColor("#C62828"))
            self.token_list.addItem(item)

    def _on_row_changed(self, row: int):
        if row < 0 or row >= len(self.tokens):
            return
        tok = self.tokens[row]
        sc = float(tok.get("score", 0.0))
        is_low = sc < self.threshold or tok.get("yi_text") == "unknown"
        self.info_label.setText(
            f"页码: {tok['page']} | 行: {tok['line_id']} | 置信度: {sc:.2f} "
            f"{'(低置信度标红必审)' if is_low else ''}"
        )
        self.yi_edit.setText(str(tok.get("yi_text", "unknown")))
        self.bbox_edit.setText(json.dumps(tok.get("bbox_px", [0, 0, 0, 0])))

        cur_ch = tok.get("yi_text", "ꀀ")
        base_cp = ord(cur_ch[0]) if cur_ch and cur_ch != "unknown" else 0xA000
        cands = [
            cur_ch if cur_ch and cur_ch != "unknown" else chr(0xA000),
            chr(0xA000 + ((base_cp - 0xA000 + 1) % 1165)),
            chr(0xA000 + ((base_cp - 0xA000 + 2) % 1165)),
        ]
        for btn, c_txt in zip(self.cand_buttons, cands):
            btn.setText(c_txt)

        crop_p = tok.get("crop_path", "")
        if crop_p and Path(crop_p).exists():
            pm = QPixmap(crop_p).scaled(220, 160, Qt.AspectRatioMode.KeepAspectRatio)
            self.crop_preview.setPixmap(pm)
        else:
            self.crop_preview.setText("无裁图文件")

        page_img = self.page_images.get(int(tok["page"]), "")
        self.page_view.show_page_with_box(page_img, tok.get("bbox_px", []), is_low)

    def _on_save_current(self):
        row = self.token_list.currentRow()
        if row < 0 or row >= len(self.tokens):
            return
        tok = self.tokens[row]
        new_yi = self.yi_edit.text().strip() or "unknown"
        try:
            new_bbox = json.loads(self.bbox_edit.text().strip())
            if not (isinstance(new_bbox, list) and len(new_bbox) == 4):
                raise ValueError("bbox 必须是 4 个整数")
            new_bbox = [int(v) for v in new_bbox]
        except Exception as exc:
            QMessageBox.warning(self, "坐标格式错误", str(exc))
            return

        tok["bbox_px"] = new_bbox
        rename_crop_on_review(tok, new_yi, self.crops_yi_dir)

        key = f"p{tok['page']}_{tok['line_id']}_{tok['token_id']}"
        self.store.save_review(key, tok["yi_text"], new_bbox)
        self.tokens_json_path.write_text(
            json.dumps(self.tokens, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        self._populate_list()
        self.token_list.setCurrentRow(row)
        QMessageBox.information(self, "已保存", f"已更新 {key} -> {tok['yi_text']}")

    def _on_next(self):
        row = self.token_list.currentRow()
        if row + 1 < self.token_list.count():
            self.token_list.setCurrentRow(row + 1)


def launch_reviewer(
    tokens_json_path: str | Path,
    page_images: Dict[int, str],
    crops_yi_dir: str | Path,
    db_path: str | Path,
):
    p = Path(tokens_json_path)
    tokens = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
    app = QApplication.instance() or QApplication(sys.argv)
    win = YiReviewerWindow(tokens, page_images, crops_yi_dir, p, db_path)
    win.show()
    if not QApplication.instance():
        sys.exit(app.exec())
    return win

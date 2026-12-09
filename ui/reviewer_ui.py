"""阶段C：PySide6 人工审核界面（支持 SQLite 断点续审、低置信度高亮与裁图自动改名）。"""
import json
import sqlite3
import sys
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)
from core.crop_namer import rename_crop_with_yi_text
from core.yi_recognizer import YiCropRecognizer


class ReviewDatabase:
    """SQLite 断点续审状态存储。"""

    def __init__(self, db_path: Path):
        self.conn = sqlite3.connect(str(db_path))
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS review_progress (
                token_key TEXT PRIMARY KEY,
                yi_text TEXT,
                status TEXT,
                crop_path TEXT
            )
            """
        )
        self.conn.commit()

    def save_decision(self, token_key: str, yi_text: str, status: str, crop_path: str) -> None:
        self.conn.execute(
            "REPLACE INTO review_progress (token_key, yi_text, status, crop_path) VALUES (?, ?, ?, ?)",
            (token_key, yi_text, status, crop_path),
        )
        self.conn.commit()

    def get_all(self) -> dict[str, dict]:
        cur = self.conn.execute("SELECT token_key, yi_text, status, crop_path FROM review_progress")
        return {row[0]: {"yi_text": row[1], "status": row[2], "crop_path": row[3]} for row in cur.fetchall()}


class YiReviewerWindow(QMainWindow):
    def __init__(self, workdir: str | Path):
        super().__init__()
        self.workdir = Path(workdir)
        self.tokens_file = self.workdir / "yi_tokens.json"
        self.db = ReviewDatabase(self.workdir / "review_state.db")
        self.recognizer = YiCropRecognizer(cache_path=str(self.workdir / "yi_verified_cache.json"))

        self.tokens: list[dict] = json.loads(self.tokens_file.read_text(encoding="utf-8"))
        self._restore_from_db()
        self.current_idx = self._find_first_unreviewed()

        self.setWindowTitle("bburmazhy - 凉山彝文裁图人工审核工作台")
        self.resize(1280, 820)
        self._build_ui()
        self._load_current_item()

    def _token_key(self, t: dict) -> str:
        return f"p{t['page']}_l{t['line_id']}_t{t['token_id']}"

    def _restore_from_db(self) -> None:
        saved = self.db.get_all()
        for t in self.tokens:
            k = self._token_key(t)
            if k in saved:
                t["yi_text"] = saved[k]["yi_text"]
                t["status"] = saved[k]["status"]
                t["crop_path"] = saved[k]["crop_path"]
                t["reviewed"] = saved[k]["status"] == "approved"

    def _find_first_unreviewed(self) -> int:
        for i, t in enumerate(self.tokens):
            if not t.get("reviewed"):
                return i
        return 0

    def _build_ui(self) -> None:
        splitter = QSplitter(Qt.Horizontal)

        # 左侧：原页大图 + 当前彝文框标注
        self.page_label = QLabel("原页预览")
        self.page_label.setAlignment(Qt.AlignCenter)
        splitter.addWidget(self.page_label)

        # 右侧：待审列表 + 裁图预览 + 彝文编辑与确认
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        self.token_list = QListWidget()
        self.token_list.currentRowChanged.connect(self._on_list_select)
        right_layout.addWidget(QLabel("待审核彝文列表（红色标示低置信度 <0.85 或 unknown）："))
        right_layout.addWidget(self.token_list, stretch=2)

        self.crop_label = QLabel("裁切图片")
        self.crop_label.setAlignment(Qt.AlignCenter)
        self.crop_label.setMinimumHeight(110)
        right_layout.addWidget(self.crop_label)

        self.info_label = QLabel("")
        right_layout.addWidget(self.info_label)

        self.yi_input = QLineEdit()
        self.yi_input.setFont(QFont("Noto Sans Yi", 20))
        self.yi_input.setPlaceholderText("输入或确认凉山彝文 Unicode 字符...")
        right_layout.addWidget(self.yi_input)

        btn_row = QHBoxLayout()
        self.btn_approve = QPushButton("确认并改名 (Enter)")
        self.btn_approve.clicked.connect(self.approve_current)
        self.btn_skip = QPushButton("暂跳过")
        self.btn_skip.clicked.connect(self.next_item)
        btn_row.addWidget(self.btn_approve)
        btn_row.addWidget(self.btn_skip)
        right_layout.addLayout(btn_row)

        self.yi_input.returnPressed.connect(self.approve_current)
        splitter.addWidget(right_panel)
        splitter.setSizes([780, 500])
        self.setCentralWidget(splitter)
        self._refresh_list_widget()

    def _refresh_list_widget(self) -> None:
        self.token_list.blockSignals(True)
        self.token_list.clear()
        for t in self.tokens:
            mark = "✓" if t.get("reviewed") else "!"
            text = f"[{mark}] P{t['page']} L{t['line_id']} T{t['token_id']} | {t['yi_text']} ({t['score']:.2f})"
            item = QListWidgetItem(text)
            if not t.get("reviewed") and (t.get("score", 0.0) < 0.85 or t["yi_text"] == "unknown"):
                item.setForeground(QColor("#D93025"))
            self.token_list.addItem(item)
        self.token_list.setCurrentRow(self.current_idx)
        self.token_list.blockSignals(False)

    def _on_list_select(self, row: int) -> None:
        if 0 <= row < len(self.tokens):
            self.current_idx = row
            self._load_current_item()

    def _load_current_item(self) -> None:
        if not self.tokens:
            return
        t = self.tokens[self.current_idx]
        self.yi_input.setText("" if t["yi_text"] == "unknown" else t["yi_text"])
        self.info_label.setText(
            f"页码: {t['page']} | 行号: {t['line_id']} | 置信度: {t['score']:.2f} | 文件: {Path(t['crop_path']).name}"
        )

        # 显示裁切图
        crop_p = Path(t["crop_path"])
        if crop_p.exists():
            pm = QPixmap(str(crop_p))
            self.crop_label.setPixmap(pm.scaled(360, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation))

        # 显示原页与高亮框
        page_p = self.workdir / "pages" / f"page_{t['page']:04d}.png"
        if page_p.exists():
            page_pm = QPixmap(str(page_p))
            painter = QPainter(page_pm)
            pen = QPen(QColor("#D93025"), 5)
            painter.setPen(pen)
            x0, y0, x1, y1 = t["bbox_px"]
            painter.drawRect(x0, y0, x1 - x0, y1 - y0)
            painter.end()
            self.page_label.setPixmap(page_pm.scaled(750, 780, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def approve_current(self) -> None:
        t = self.tokens[self.current_idx]
        final_yi = self.yi_input.text().strip()
        if not final_yi:
            QMessageBox.warning(self, "提示", "请输入有效的凉山彝文后再确认。")
            return

        new_crop = rename_crop_with_yi_text(t["crop_path"], final_yi)
        t["yi_text"] = final_yi
        t["crop_path"] = str(new_crop.as_posix())
        t["reviewed"] = True
        t["status"] = "approved"
        t["score"] = 1.0

        self.recognizer.update_verified_cache(new_crop, final_yi)
        self.db.save_decision(self._token_key(t), final_yi, "approved", t["crop_path"])
        self.tokens_file.write_text(json.dumps(self.tokens, ensure_ascii=False, indent=2), encoding="utf-8")

        self._refresh_list_widget()
        self.next_item()

    def next_item(self) -> None:
        if self.current_idx + 1 < len(self.tokens):
            self.current_idx += 1
            self.token_list.setCurrentRow(self.current_idx)
            self._load_current_item()
        else:
            QMessageBox.information(self, "完成", "已到达最后一条彝文，所有审核结果已保存！")


def launch_reviewer(workdir: str | Path) -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    win = YiReviewerWindow(workdir)
    win.show()
    app.exec()

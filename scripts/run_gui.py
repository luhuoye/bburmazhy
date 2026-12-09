"""一键启动图形界面或工作流辅助脚本。"""
import sys
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtCore import QProcess


class LauncherWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("bburmazhy - 《彝汉大词典》Windows 桌面打包版启动器")
        self.resize(780, 520)
        self.proc = QProcess(self)
        self.proc.readyReadStandardOutput.connect(self._append_out)
        self.proc.readyReadStandardError.connect(self._append_err)
        self._init_ui()

    def _init_ui(self):
        root = QWidget()
        layout = QVBoxLayout(root)

        pdf_row = QHBoxLayout()
        self.pdf_edit = QLineEdit()
        self.pdf_edit.setPlaceholderText("选择扫描版《彝汉大词典》PDF 文件...")
        btn_browse = QPushButton("选择 PDF")
        btn_browse.clicked.connect(self._choose_pdf)
        pdf_row.addWidget(QLabel("输入 PDF:"))
        pdf_row.addWidget(self.pdf_edit)
        pdf_row.addWidget(btn_browse)
        layout.addLayout(pdf_row)

        wd_row = QHBoxLayout()
        self.wd_edit = QLineEdit("workspace/dict_run")
        wd_row.addWidget(QLabel("工作目录:"))
        wd_row.addWidget(self.wd_edit)
        layout.addLayout(wd_row)

        btn_row = QHBoxLayout()
        self.btn_prep = QPushButton("1. 渲染与彝文裁图识别")
        self.btn_prep.clicked.connect(self._run_prepare)
        self.btn_rev = QPushButton("2. 打开彝文审核窗口")
        self.btn_rev.clicked.connect(self._run_review)
        self.btn_fin = QPushButton("3. 掩膜补识合并与导出")
        self.btn_fin.clicked.connect(self._run_finalize)
        btn_row.addWidget(self.btn_prep)
        btn_row.addWidget(self.btn_rev)
        btn_row.addWidget(self.btn_fin)
        layout.addLayout(btn_row)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        layout.addWidget(self.log_box)

        self.setCentralWidget(root)

    def _exe_path(self) -> str:
        if getattr(sys, "frozen", False):
            return str(Path(sys.executable).parent / "bburmazhy.exe")
        return sys.executable

    def _base_args(self, subcmd: list[str]) -> list[str]:
        if getattr(sys, "frozen", False):
            return subcmd
        return ["main.py"] + subcmd

    def _choose_pdf(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择 PDF 文件", "", "PDF Files (*.pdf)")
        if path:
            self.pdf_edit.setText(path)

    def _run_prepare(self):
        pdf = self.pdf_edit.text().strip()
        if not pdf:
            self.log_box.append("请先选择输入 PDF 文件。")
            return
        self._start_cmd(["prepare", "--pdf", pdf, "--workdir", self.wd_edit.text().strip()])

    def _run_review(self):
        self._start_cmd(["review", "--workdir", self.wd_edit.text().strip()])

    def _run_finalize(self):
        self._start_cmd(["finalize", "--workdir", self.wd_edit.text().strip()])

    def _start_cmd(self, subcmd: list[str]):
        exe = self._exe_path()
        args = self._base_args(subcmd)
        self.log_box.append(f"执行: {exe} {' '.join(args)}")
        self.proc.start(exe, args)

    def _append_out(self):
        data = bytes(self.proc.readAllStandardOutput()).decode("utf-8", errors="replace")
        self.log_box.append(data.strip())

    def _append_err(self):
        data = bytes(self.proc.readAllStandardError()).decode("utf-8", errors="replace")
        self.log_box.append(data.strip())


def main():
    app = QApplication(sys.argv)
    win = LauncherWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

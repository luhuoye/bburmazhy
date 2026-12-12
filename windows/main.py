import sys
from PySide6.QtWidgets import QApplication
from app.main_window import MainWindow
app=QApplication(sys.argv)
app.setApplicationName("bburmazhy")
w=MainWindow(); w.show()
sys.exit(app.exec())

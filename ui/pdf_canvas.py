from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QRubberBand
from PySide6.QtGui import QPixmap, QColor
from PySide6.QtCore import Qt, QRect, QPoint, QRectF, Signal

class PdfCanvas(QGraphicsView):
    cropSelected = Signal(int, int, int, int)
    def __init__(self):
        super().__init__()
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.pix_item = None
        self.rubber = QRubberBand(QRubberBand.Shape.Rectangle, self.viewport())
        self.origin = QPoint()
        self.selecting = False
        self.setBackgroundBrush(QColor("#555555"))

    def set_image(self, path):
        self.scene.clear()
        pix = QPixmap(str(path))
        if pix.isNull():
            return
        self.pix_item = self.scene.addPixmap(pix)
        self.scene.setSceneRect(QRectF(pix.rect()))
        self.fitInView(self.scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.pix_item:
            self.origin = event.position().toPoint()
            self.rubber.setGeometry(QRect(self.origin, self.origin))
            self.rubber.show()
            self.selecting = True
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.selecting:
            self.rubber.setGeometry(QRect(self.origin, event.position().toPoint()).normalized())
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.selecting and event.button() == Qt.MouseButton.LeftButton:
            self.rubber.hide()
            rect = self.rubber.geometry().normalized()
            p1 = self.mapToScene(rect.topLeft()).toPoint()
            p2 = self.mapToScene(rect.bottomRight()).toPoint()
            if self.pix_item:
                bounds = self.pix_item.boundingRect().toRect()
                x0=max(bounds.left(), min(p1.x(), p2.x()))
                y0=max(bounds.top(), min(p1.y(), p2.y()))
                x1=min(bounds.right(), max(p1.x(), p2.x()))
                y1=min(bounds.bottom(), max(p1.y(), p2.y()))
                if x1>x0 and y1>y0:
                    self.cropSelected.emit(x0,y0,x1,y1)
            self.selecting = False
        else:
            super().mouseReleaseEvent(event)

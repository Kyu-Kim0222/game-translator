"""영역 선택 번역 (FR-9): 화면을 어둡게 덮고, 마우스로 끌어서 번역할 영역을 고른다.

Esc 또는 마우스 오른쪽 버튼을 누르면 취소한다.
고른 영역은 화면 실제 픽셀 좌표 (왼쪽, 위, 오른쪽, 아래)로 돌려준다.
"""
from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QWidget

MIN_SIZE = 20  # 이보다 작게 끌면 실수로 클릭한 것으로 본다


class RegionPicker(QWidget):
    picked = Signal(tuple)  # (왼쪽, 위, 오른쪽, 아래)

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.CrossCursor)
        self.start = self.end = None

    def open(self):
        self.setGeometry(QGuiApplication.primaryScreen().virtualGeometry())  # 모니터 여러 개도 다 덮는다
        self.start = self.end = None
        self.show()
        self.activateWindow()
        self.setFocus()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self.close()
            return
        self.start = self.end = event.position().toPoint()
        self.update()

    def mouseMoveEvent(self, event):
        if self.start is not None:
            self.end = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event):
        if self.start is None:
            return
        rect = QRect(self.start, self.end).normalized()
        self.close()
        if rect.width() >= MIN_SIZE and rect.height() >= MIN_SIZE:
            top_left = self.mapToGlobal(rect.topLeft())
            self.picked.emit((top_left.x(), top_left.y(), top_left.x() + rect.width(), top_left.y() + rect.height()))

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 110))
        if self.start is not None:
            rect = QRect(self.start, self.end).normalized()
            p.setCompositionMode(QPainter.CompositionMode_Clear)  # 고른 영역은 밝게 비워 보인다
            p.fillRect(rect, Qt.transparent)
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            p.setPen(QPen(QColor(52, 120, 246), 3))
            p.drawRect(rect)
        font = QFont("Malgun Gothic")
        font.setPixelSize(22)
        p.setFont(font)
        p.setPen(QColor(255, 255, 255))
        p.drawText(QRect(QPoint(0, 40), self.rect().size()), Qt.AlignHCenter | Qt.AlignTop,
                   "번역할 영역을 마우스로 끌어서 고르세요   (취소: Esc)")

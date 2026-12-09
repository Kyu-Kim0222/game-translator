"""처음 실행할 때 사용법 안내 창보다 먼저 보여 주는 비둘기 그림 (assets/intro.png).

그림 안에 그려진 버튼을 누를 수 있다.
- "다음 >"   → 사용법 안내 창으로 넘어간다
- "건너뛰기" → 안내 창 없이 바로 시작한다
창을 닫거나 Esc를 누르면 "다음"과 같다 (안내를 놓치지 않게).
"""
from pathlib import Path

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QDialog

from src import icons
from src.welcome import WIDTH, max_height

IMAGE = Path(__file__).parent.parent / "assets" / "intro.png"
# 그림 원본(768×1279) 안의 버튼 위치
NEXT = QRect(239, 1121, 289, 77)
SKIP = QRect(300, 1215, 170, 55)


class Intro(QDialog):
    def __init__(self):
        super().__init__(None, Qt.WindowStaysOnTopHint)
        self.setWindowTitle("뭐라노?")
        self.setWindowIcon(icons.icon())
        self.original = QPixmap(str(IMAGE))
        # 안내 창과 같은 폭으로, 단 화면 높이를 넘지 않게 줄인다
        self.scale = min(WIDTH / self.original.width(), max_height() / self.original.height())
        self.pix = self.original.scaled(int(self.original.width() * self.scale), int(self.original.height() * self.scale),
                                        Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.setFixedSize(self.pix.size())
        self.setMouseTracking(True)
        self.skipped = False

    def _hit(self, pos, rect):
        x, y = pos.x() / self.scale, pos.y() / self.scale
        return rect.contains(int(x), int(y))

    def paintEvent(self, _):
        QPainter(self).drawPixmap(0, 0, self.pix)

    def mouseMoveEvent(self, event):
        over = self._hit(event.position(), NEXT) or self._hit(event.position(), SKIP)
        self.setCursor(Qt.PointingHandCursor if over else Qt.ArrowCursor)

    def mouseReleaseEvent(self, event):
        if self._hit(event.position(), NEXT):
            self.accept()
        elif self._hit(event.position(), SKIP):
            self.skipped = True
            self.accept()

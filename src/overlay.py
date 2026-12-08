"""T1.5: 번역 결과를 게임 위에 띄우는 투명 창.

- 항상 맨 위에 있고, 마우스 클릭은 그대로 게임으로 통과한다.
- 게임 창과 완전히 따로 있는 창이라 게임 프로세스를 건드리지 않는다.
- 지금은 원문 위치에 어두운 상자를 그리고 그 안에 한국어를 쓴다.
  배경색을 원문과 맞추는 것은 T1.6에서 한다.
"""
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QWidget

PAD = 4
MIN_FONT = 11


class Overlay(QWidget):
    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)  # 게임이 계속 키보드 입력을 받도록
        self.items = []  # [(box, 원문 한 줄 높이, 한국어)] box는 게임 창 기준 좌표
        self.status = ""

    def show_over(self, window_rect):
        l, t, r, b = window_rect
        self.setGeometry(l, t, r - l, b - t)
        self.items = []
        self.show()

    def add(self, box, line_height, text):
        self.items.append((box, line_height, text))
        self.update()

    def set_status(self, text):
        self.status = text
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for (l, t, r, b), line_height, text in self.items:
            # 원문 글자 크기에서 시작해, 원문 상자 안에 다 들어갈 때까지 글자를 줄인다
            width = max(r - l, 60)
            size = max(MIN_FONT, int(line_height * 0.75))
            font = QFont("Malgun Gothic")
            while True:
                font.setPixelSize(size)
                need = QFontMetrics(font).boundingRect(QRect(0, 0, width, 10000), Qt.TextWordWrap, text)
                if need.height() <= b - t or size <= MIN_FONT:
                    break
                size -= 1
            # 최소 크기로도 안 들어가면 상자를 아래로 늘린다 (말풍선 대체는 T1.6에서)
            rect = QRect(l - PAD, t - PAD, width + 2 * PAD, max(b - t, need.height()) + 2 * PAD)
            p.setFont(font)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(20, 20, 25))  # 불투명: 원문이 비쳐 보이지 않게
            p.drawRoundedRect(rect, 4, 4)
            p.setPen(QColor(255, 255, 255))
            p.drawText(rect.adjusted(PAD, PAD, -PAD, -PAD), Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignTop, text)
        if self.status:
            font = QFont("Malgun Gothic")
            font.setPixelSize(16)
            p.setFont(font)
            rect = QRect(10, 10, 260, 30)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 180))
            p.drawRoundedRect(rect, 6, 6)
            p.setPen(QColor(255, 220, 120))
            p.drawText(rect, Qt.AlignCenter, self.status)

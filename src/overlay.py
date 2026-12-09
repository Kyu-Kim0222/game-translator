"""T1.5: 번역 결과를 게임 위에 띄우는 투명 창.

- 항상 맨 위에 있고, 마우스 클릭은 그대로 게임으로 통과한다.
- 게임 창과 완전히 따로 있는 창이라 게임 프로세스를 건드리지 않는다.
- 원문 자리를 원래 배경색 상자로 가리고, 원문과 비슷한 글자색으로 한국어를 쓴다 (T1.6).
- 화면 캡처에서 빠지도록 설정한다. 그래서 다음 번역·화면 변화 감지가 이 창을 게임 화면으로 착각하지 않는다.
"""
import ctypes

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QWidget

PAD = 4
MIN_FONT = 11
WDA_NONE, WDA_EXCLUDEFROMCAPTURE = 0x0, 0x11  # Windows 10 2004 이상
# 보통은 띄어쓰기에서 줄을 바꾸고, 한 단어가 상자보다 넓으면 글자 단위로 바꾼다 (한국어는 그래도 읽힌다)
WORD, ANYWHERE = Qt.TextWordWrap, Qt.TextWrapAnywhere


class Overlay(QWidget):
    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)  # 게임이 계속 키보드 입력을 받도록
        self.items = []  # [(box, 원문 한 줄 높이, 한국어, 배경색, 글자색)] box는 게임 창 기준 좌표
        self.status = ""

    def showEvent(self, event):
        self.set_capturable(False)
        super().showEvent(event)

    def set_capturable(self, yes):
        """False면 화면 캡처에 이 창이 찍히지 않는다. 문제 저장(F10)할 때만 잠깐 True로 바꾼다."""
        ctypes.windll.user32.SetWindowDisplayAffinity(int(self.winId()), WDA_NONE if yes else WDA_EXCLUDEFROMCAPTURE)

    def show_over(self, window_rect):
        l, t, r, b = window_rect
        self.setGeometry(l, t, r - l, b - t)
        self.items = []
        self.show()

    def add(self, box, line_height, text, bg, fg, centered=False):
        self.items.append((box, line_height, text, bg, fg, centered))
        self.update()

    def set_status(self, text):
        self.status = text
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        layouts = []
        for (l, t, r, b), line_height, text, bg, fg, centered in self.items:
            # 원문 글자 크기에서 시작해, 원문 상자 안에 (높이도 폭도) 다 들어갈 때까지 글자를 줄인다
            width = max(r - l, 60)
            # 한글은 영어 소문자보다 키가 커서, 원문 줄 높이의 60%로 시작해야 크기가 비슷해 보인다
            size = max(MIN_FONT, int(line_height * 0.6))
            font = QFont("Malgun Gothic")
            while True:
                font.setPixelSize(size)
                wrap = WORD
                need = QFontMetrics(font).boundingRect(QRect(0, 0, width, 10000), wrap, text)
                if need.width() > width:
                    wrap = ANYWHERE
                    need = QFontMetrics(font).boundingRect(QRect(0, 0, width, 10000), wrap, text)
                if need.height() <= b - t or size <= MIN_FONT:
                    break
                size -= 1
            # 최소 크기로도 안 들어가면 상자를 아래로 늘린다
            # 기울어진(이탤릭) 글자는 OCR 상자 밖으로 조금 삐져나와서, 글자 높이에 비례해 조금 더 넓게 덮는다
            pad = max(PAD, int(line_height * 0.12))
            rect = QRect(l - pad, t - PAD, width + 2 * pad, max(b - t, need.height()) + 2 * PAD)
            # 한 줄짜리는 세로 가운데, 원문이 가운데 정렬이면 가로도 가운데
            align = (Qt.AlignHCenter if centered else Qt.AlignLeft) | (Qt.AlignVCenter if need.height() < b - t else Qt.AlignTop)
            layouts.append((rect, font, wrap | align, text, bg, fg))
        # 배경 상자를 모두 먼저 칠하고 글자는 나중에 쓴다.
        # 그래야 옆 문단의 상자가 이미 쓴 글자의 위아래를 덮어 잘라 먹지 않는다.
        p.setPen(Qt.NoPen)
        for rect, _, _, _, bg, _ in layouts:
            p.setBrush(QColor(*bg))  # 원래 배경색, 불투명: 원문이 비쳐 보이지 않게
            p.drawRect(rect)
        for rect, font, wrap, text, _, fg in layouts:
            p.setFont(font)
            p.setPen(QColor(*fg))
            p.drawText(rect.adjusted(PAD, PAD, -PAD, -PAD), wrap, text)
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

"""프로그램 아이콘 (작업 표시줄, 안내 창, exe). 코드로 그려서 그림 파일이 따로 필요 없다.

STYLE로 디자인을 고른다. 번역이 꺼져 있으면(on=False) 같은 모양을 회색으로 그린다.
"""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap

STYLE = 1  # 1~4 (아이콘 시안 번호)


def _font(px, bold=True):
    f = QFont("Malgun Gothic")
    f.setPixelSize(px)
    f.setBold(bold)
    return f


def _gradient(on, top, bottom):
    g = QLinearGradient(0, 0, 0, 256)
    if on:
        g.setColorAt(0, QColor(top))
        g.setColorAt(1, QColor(bottom))
    else:
        g.setColorAt(0, QColor("#B8BCC6"))
        g.setColorAt(1, QColor("#8A8F9C"))
    return g


def _bubble(x, y, w, h, tail_left):
    """말풍선 모양 (둥근 사각형 + 아래쪽 꼬리)."""
    path = QPainterPath()
    path.addRoundedRect(QRectF(x, y, w, h), h * 0.28, h * 0.28)
    tx = x + w * (0.22 if tail_left else 0.78)
    tail = QPainterPath()
    tail.moveTo(tx - 14, y + h - 2)
    tail.lineTo(tx + (-22 if tail_left else 22), y + h + 26)
    tail.lineTo(tx + 14, y + h - 2)
    tail.closeSubpath()
    return path.united(tail)


def _draw(p, style, on):
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    p.setPen(Qt.NoPen)
    if style == 1:  # 둥근 사각형 + "번" (파랑→보라 그라데이션)
        p.setBrush(_gradient(on, "#4F7BFF", "#7B5CFF"))
        p.drawRoundedRect(QRectF(8, 8, 240, 240), 64, 64)
        p.setPen(QColor("white"))
        p.setFont(_font(150))
        p.drawText(QRectF(0, 0, 256, 256), Qt.AlignCenter, "번")
    elif style == 2:  # 겹친 말풍선 두 개: 뒤 "A", 앞 "가"
        p.setBrush(QColor("#C9D6FF") if on else QColor("#D5D8DE"))
        p.drawPath(_bubble(10, 14, 150, 118, True))
        p.setPen(QColor("#3B5BDB") if on else QColor("#7A7F8A"))
        p.setFont(_font(84))
        p.drawText(QRectF(10, 14, 150, 118), Qt.AlignCenter, "A")
        p.setPen(Qt.NoPen)
        p.setBrush(_gradient(on, "#4F7BFF", "#3B5BDB"))
        p.drawPath(_bubble(92, 96, 154, 124, False))
        p.setPen(QColor("white"))
        p.setFont(_font(88))
        p.drawText(QRectF(92, 96, 154, 124), Qt.AlignCenter, "가")
    elif style == 3:  # 동그라미 안에 "A → 가" (민트)
        p.setBrush(_gradient(on, "#20C997", "#0CA678"))
        p.drawEllipse(QRectF(8, 8, 240, 240))
        p.setPen(QColor("white"))
        p.setFont(_font(78))
        p.drawText(QRectF(18, 40, 110, 110), Qt.AlignCenter, "A")
        p.drawText(QRectF(118, 108, 120, 120), Qt.AlignCenter, "가")
        p.setPen(QPen(QColor(255, 255, 255, 230), 11, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawLine(QPointF(104, 112), QPointF(140, 140))  # 화살표 몸통
        p.drawPolyline([QPointF(118, 142), QPointF(140, 140), QPointF(138, 118)])  # 화살촉
    else:  # 4: 둥근 사각형 안 흰 말풍선 + "가" (코랄)
        p.setBrush(_gradient(on, "#FF7A59", "#F0476B"))
        p.drawRoundedRect(QRectF(8, 8, 240, 240), 64, 64)
        p.setBrush(QColor("white"))
        p.drawPath(_bubble(44, 50, 168, 128, True))
        p.setPen(QColor("#F0476B") if on else QColor("#8A8F9C"))
        p.setFont(_font(96))
        p.drawText(QRectF(44, 50, 168, 128), Qt.AlignCenter, "가")


def pixmap(size=256, on=True, style=None):
    pix = QPixmap(256, 256)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    _draw(p, style or STYLE, on)
    p.end()
    return pix.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def icon(on=True, style=None):
    result = QIcon()
    for size in (16, 24, 32, 48, 64, 256):
        result.addPixmap(pixmap(size, on, style))
    return result

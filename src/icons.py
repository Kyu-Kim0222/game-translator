"""프로그램 아이콘 (작업 표시줄, 안내 창, exe): "뭐라노?" 비둘기 그림 (assets/icon.png).

번역이 꺼져 있으면(on=False) 회색 그림(assets/icon_off.png)을 쓴다.
"""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap

ASSETS = Path(__file__).parent.parent / "assets"


def pixmap(size=256, on=True):
    pix = QPixmap(str(ASSETS / ("icon.png" if on else "icon_off.png")))
    return pix.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def icon(on=True):
    result = QIcon()
    for size in (16, 24, 32, 48, 64, 256):
        result.addPixmap(pixmap(size, on))
    return result

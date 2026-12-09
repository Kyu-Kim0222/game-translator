"""프로그램 아이콘 (작업 표시줄, 안내 창, exe): "뭐라노?" 비둘기 그림 (assets/icon.png).

번역이 꺼져 있으면(on=False) 회색 그림(assets/icon_off.png)을 쓴다.
"""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap

ASSETS = Path(__file__).parent.parent / "assets"


def pixmap(size=256, on=True, name="icon"):
    pix = QPixmap(str(ASSETS / (f"{name}.png" if on else f"{name}_off.png")))
    return pix.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def icon(on=True, name="icon"):
    result = QIcon()
    for size in (16, 24, 32, 48, 64, 256):
        result.addPixmap(pixmap(size, on, name))
    return result


def tray(on=True):
    """작업 표시줄 트레이용: 작게 봐도 잘 보이게 비둘기 얼굴만 동그랗게 자른 그림 (assets/tray.png)."""
    return icon(on, "tray")

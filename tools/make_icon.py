"""exe 파일 아이콘(icon.ico)을 src/icons.py의 디자인으로 만든다. 설치 파일을 만들기 전에 실행한다.

실행: python tools/make_icon.py
"""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from PIL import Image  # noqa: E402
from PySide6.QtCore import QBuffer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from src import icons  # noqa: E402

app = QApplication(sys.argv)
buf = QBuffer()
buf.open(QBuffer.ReadWrite)
icons.pixmap(256).save(buf, "PNG")
out = Path(__file__).parent.parent / "icon.ico"
Image.open(io.BytesIO(bytes(buf.data()))).save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (256, 256)])
print("만듦:", out)

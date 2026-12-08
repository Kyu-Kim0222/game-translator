"""T1.2: 이미지에서 글자와 그 위치를 읽는다 (RapidOCR, 무료·오프라인).

왜 RapidOCR인가: docs/decisions/0004-ocr-engine.md

사용 예:
    from PIL import Image
    from src.ocr import read_lines
    for line in read_lines(Image.open("shot.png")):
        print(line["text"], line["box"])   # box = (왼쪽, 위, 오른쪽, 아래) 픽셀
"""
import numpy as np
from PIL import Image
from rapidocr import RapidOCR

# 게임 글자는 기울어져 있지 않으므로 글자 방향 판별(cls)을 끈다.
# 끄면 더 빠르고, 마인크래프트 화면에서 오히려 더 정확했다 (92% → 99%).
_engine = RapidOCR(params={"Global.use_cls": False, "Global.log_level": "error"})


def read_lines(image: Image.Image):
    """이미지 속 글자를 줄 단위로 돌려준다: [{"text": str, "box": (l, t, r, b)}, ...]"""
    result = _engine(np.array(image.convert("RGB")))
    if result.txts is None:
        return []
    lines = []
    for text, points in zip(result.txts, result.boxes):
        xs, ys = points[:, 0], points[:, 1]
        lines.append({"text": text, "box": (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))})
    return lines

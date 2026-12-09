"""T1.2: 이미지에서 글자와 그 위치를 읽는다 (RapidOCR, 무료·오프라인).

왜 RapidOCR인가: docs/decisions/0004-ocr-engine.md

사용 예:
    from PIL import Image
    from src.ocr import read_lines
    for line in read_lines(Image.open("shot.png")):
        print(line["text"], line["box"])   # box = (왼쪽, 위, 오른쪽, 아래) 픽셀
"""
import unicodedata

import numpy as np
from PIL import Image
from rapidocr import RapidOCR

# 게임 글자는 기울어져 있지 않으므로 글자 방향 판별(cls)을 끈다.
# 끄면 더 빠르고, 마인크래프트 화면에서 오히려 더 정확했다 (92% → 99%).
# 단어별 위치(word_box)도 받아서, 줄 끝에 붙은 아이콘을 글자로 착각한 부분을 잘라낸다.
_engine = RapidOCR(params={"Global.use_cls": False, "Global.log_level": "error",
                           "EngineConfig.onnxruntime.use_dml": True,
                           "Global.return_word_box": True})


def _is_icon(word, score):
    """아이콘·그림을 글자로 잘못 읽은 조각: 확신이 낮은 1~2글자짜리 특수문자 (예: 주괴 그림 → 'è').
    'XP'처럼 평범한 영어·숫자, 목록 앞의 '–' 같은 문장부호는 아이콘으로 보지 않는다."""
    w = word.strip()
    looks_like_text = (any(c.isascii() and c.isalnum() for c in w)  # 영어·숫자가 하나라도 있으면 글자 (예: OCR이 "be"를 "bé"로 읽음)
                       or all(unicodedata.category(c).startswith("P") for c in w))  # 목록 앞 '–' 같은 문장부호
    return score < 0.85 and len(w) <= 2 and not looks_like_text


def read_lines(image: Image.Image):
    """이미지 속 글자를 줄 단위로 돌려준다: [{"text": str, "box": (l, t, r, b)}, ...]
    box는 실제 글자만 감싼다. 줄 앞뒤에 붙은 아이콘은 빼서, 번역 상자가 그림을 가리지 않게 한다."""
    result = _engine(np.array(image.convert("RGB")))
    if result.txts is None:
        return []
    lines = []
    for words in result.word_results:
        words = list(words)
        while words and _is_icon(words[-1][0], words[-1][1]):
            words.pop()
        while words and _is_icon(words[0][0], words[0][1]):
            words.pop(0)
        if not words:
            continue
        points = np.array([p for _, _, box in words for p in box])
        xs, ys = points[:, 0], points[:, 1]
        lines.append({"text": " ".join(w for w, _, _ in words),
                      "box": (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))})
    return lines

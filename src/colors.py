"""T1.6: 원문 자리의 배경색과 글자색을 캡처 화면에서 읽는다.

번역 상자를 원래 배경과 같은 색으로 칠하고, 글자도 원문과 비슷한 색으로 쓰기 위해서다.
캡처한 이미지의 픽셀만 보는 계산이라 메모리·그래픽카드를 거의 쓰지 않는다.
numpy로 한꺼번에 계산해서 큰 문단도 몇 ms 안에 끝난다.
"""
import numpy as np
from PIL import Image

MARGIN = 3  # 원문 상자 바로 바깥 몇 픽셀을 배경으로 본다


def as_array(image: Image.Image):
    """화면 이미지를 한 번만 숫자 배열로 바꿔 두면, 문단마다 다시 바꾸지 않아도 된다."""
    return np.asarray(image.convert("RGB"), dtype=np.int32)


def box_colors(image, box):
    """(배경색, 글자색)을 RGB 튜플로 돌려준다. image는 PIL 이미지 또는 as_array() 결과."""
    img = image if isinstance(image, np.ndarray) else as_array(image)
    h, w, _ = img.shape
    l, t, r, b = box
    l, t = max(l - MARGIN, 0), max(t - MARGIN, 0)
    r, b = min(r + MARGIN, w - 1), min(b + MARGIN, h - 1)

    # 배경: 상자 테두리 위 픽셀의 중앙값
    edge = np.concatenate([img[t, l:r + 1], img[b, l:r + 1], img[t:b + 1, l], img[t:b + 1, r]])
    bg = np.median(edge, axis=0)

    # 글자: 상자 안에서 배경과 가장 다른 픽셀들(상위 5%)의 중앙값. 글자 가장자리의 흐린 픽셀은 빠진다.
    inside = img[t:b:2, l:r:2].reshape(-1, 3)
    dist = np.sqrt(((inside - bg) ** 2).sum(axis=1))
    k = max(len(inside) // 20, 1)
    top = inside[np.argpartition(dist, len(dist) - k)[-k:]]  # 전체 정렬 없이 상위 5%만 고른다
    fg = np.median(top, axis=0)

    bg, fg = tuple(int(v) for v in bg), tuple(int(v) for v in fg)
    # 글자색이 배경과 너무 비슷하면 읽기 어려우니 흰색/검은색 중 잘 보이는 쪽으로 바꾼다
    if sum((a - c) ** 2 for a, c in zip(fg, bg)) ** 0.5 < 120:
        brightness = 0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]
        fg = (20, 20, 20) if brightness > 140 else (245, 245, 245)
    return bg, fg

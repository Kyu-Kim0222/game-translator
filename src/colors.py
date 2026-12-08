"""T1.6: 원문 자리의 배경색과 글자색을 캡처 화면에서 읽는다.

번역 상자를 원래 배경과 같은 색으로 칠하고, 글자도 원문과 비슷한 색으로 쓰기 위해서다.
캡처한 이미지의 픽셀 몇 개만 보는 계산이라 메모리·그래픽카드를 거의 쓰지 않는다.
"""
from PIL import Image

MARGIN = 3  # 원문 상자 바로 바깥 몇 픽셀을 배경으로 본다


def _distance(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def _median(colors):
    return tuple(sorted(c[i] for c in colors)[len(colors) // 2] for i in range(3))


def box_colors(image: Image.Image, box):
    """(배경색, 글자색)을 RGB 튜플로 돌려준다."""
    img = image.convert("RGB")
    l, t, r, b = box
    l, t = max(l - MARGIN, 0), max(t - MARGIN, 0)
    r, b = min(r + MARGIN, img.width - 1), min(b + MARGIN, img.height - 1)

    # 배경: 상자 테두리 위의 픽셀 중 가장 흔한 쪽(중앙값)
    edge = [img.getpixel((x, y)) for x in range(l, r + 1, 2) for y in (t, b)]
    edge += [img.getpixel((x, y)) for y in range(t, b + 1, 2) for x in (l, r)]
    bg = _median(edge)

    # 글자: 상자 안에서 배경과 가장 다른 픽셀들(상위 5%)의 중앙값. 글자 가장자리의 흐린 픽셀은 빠진다.
    inside = [img.getpixel((x, y)) for x in range(l, r, 2) for y in range(t, b, 2)]
    inside.sort(key=lambda c: _distance(c, bg), reverse=True)
    fg = _median(inside[: max(len(inside) // 20, 1)])

    # 글자색이 배경과 너무 비슷하면 읽기 어려우니 흰색/검은색 중 잘 보이는 쪽으로 바꾼다
    if _distance(fg, bg) < 120:
        brightness = 0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]
        fg = (20, 20, 20) if brightness > 140 else (245, 245, 245)
    return bg, fg

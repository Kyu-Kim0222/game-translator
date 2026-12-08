"""T0.3a: 실제 게임 스크린샷 대신 쓸 합성 테스트 이미지를 만든다.

각 이미지마다 정답 파일(JSON)을 같이 만든다. 정답에는 줄마다
원문 텍스트, 언어(en/ko), 이미지 안 위치(상자 좌표)가 들어 있다.
나중에 OCR(T1.2)과 한국어 거르기(T1.3)를 이 정답과 비교해 검사한다.

실행: python tests/make_synthetic_fixtures.py
결과: tests/fixtures/synthetic/*.png, *.json
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent / "fixtures" / "synthetic"
FONTS = Path("C:/Windows/Fonts")

# 스타일 하나 = 배경색, 글자색, 글꼴, 글자 크기, 픽셀 글꼴 흉내 여부
STYLES = {
    # 카드 설명 느낌: 어두운 판 위 밝은 글자
    "card": dict(bg=(40, 44, 52), fg=(235, 230, 215), font="georgia.ttf", size=26, pixel=False),
    # 마인크래프트 툴팁 느낌: 작은 글자를 계단 모양으로 키워 픽셀 글꼴처럼 만든다
    "tooltip": dict(bg=(24, 8, 32), fg=(255, 255, 255), font="consola.ttf", size=11, pixel=True),
    # 대화/자막 느낌: 반투명 검정 띠 위 흰 글자
    "dialog": dict(bg=(15, 15, 15), fg=(250, 250, 250), font="arial.ttf", size=24, pixel=False),
}
KOREAN_FONT = "malgun.ttf"  # 한글은 한글 글꼴이 있어야 그려진다
PIXEL_SCALE = 3
PAD = 16
LINE_GAP = 8

# (이름, 스타일, [(텍스트, 언어), ...]) — 문장은 이 프로젝트용으로 직접 쓴 것이다
SAMPLES = [
    ("card_01", "card", [("Strike", "en"), ("Deal 6 damage.", "en")]),
    ("card_02", "card", [("Defend", "en"), ("Gain 5 Block.", "en")]),
    ("card_03", "card", [("Bash", "en"), ("Deal 8 damage.", "en"), ("Apply 2 Vulnerable.", "en")]),
    ("card_04", "card", [("Iron Wave", "en"), ("Gain 5 Block.", "en"), ("Deal 5 damage.", "en")]),
    ("card_05", "card", [("Shrug It Off", "en"), ("Gain 8 Block.", "en"), ("Draw 1 card.", "en")]),
    ("tooltip_01", "tooltip", [("Copper Ingot", "en"), ("Used to craft basic machines.", "en")]),
    ("tooltip_02", "tooltip", [("Quest: Getting Started", "en"), ("Craft a wooden pickaxe.", "en"), ("Reward: 5 XP", "en")]),
    ("tooltip_03", "tooltip", [("Guide Book", "en"), ("Right-click to open the guide.", "en"), ("Chapter 1: Basics", "en")]),
    ("dialog_01", "dialog", [("Merchant: Need anything? I have rare goods today.", "en")]),
    ("dialog_02", "dialog", [("Captain: Hold this position until reinforcements arrive.", "en")]),
    # T1.3용: 한국어가 섞인 이미지. 한국어 줄과 숫자만 있는 줄은 번역 대상이 아니다
    ("mixed_01", "dialog", [("상인: 오늘은 특별한 물건이 있어.", "ko"), ("Buy 3 potions for 50 gold.", "en")]),
    ("mixed_02", "card", [("타격", "ko"), ("Deal 9 damage.", "en"), ("120", "num")]),
]


def font_for(style, text, lang):
    name = KOREAN_FONT if lang == "ko" else style["font"]
    return ImageFont.truetype(str(FONTS / name), style["size"])


def render(style_name, lines):
    style = STYLES[style_name]
    measure = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    boxes, y, width = [], PAD, 0
    for text, lang in lines:
        l, t, r, b = measure.textbbox((PAD, y), text, font=font_for(style, text, lang))
        boxes.append((l, t, r, b))
        width = max(width, r)
        y = b + LINE_GAP
    img = Image.new("RGB", (width + PAD, y - LINE_GAP + PAD), style["bg"])
    draw = ImageDraw.Draw(img)
    if style["pixel"]:
        draw.fontmode = "1"  # 안티앨리어싱 끄기 → 픽셀 글꼴처럼 각진 글자
    ys = [PAD] + [b + LINE_GAP for _, _, _, b in boxes[:-1]]
    for (text, lang), y in zip(lines, ys):
        draw.text((PAD, y), text, font=font_for(style, text, lang), fill=style["fg"])
    if style["pixel"]:
        img = img.resize((img.width * PIXEL_SCALE, img.height * PIXEL_SCALE), Image.NEAREST)
        boxes = [tuple(v * PIXEL_SCALE for v in box) for box in boxes]
    return img, boxes


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, style_name, lines in SAMPLES:
        img, boxes = render(style_name, lines)
        img.save(OUT / f"{name}.png")
        truth = {
            "image": f"{name}.png",
            "style": style_name,
            "lines": [
                {"text": text, "lang": lang, "box": list(box)}
                for (text, lang), box in zip(lines, boxes)
            ],
        }
        (OUT / f"{name}.json").write_text(json.dumps(truth, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(SAMPLES)}개 이미지 생성 → {OUT}")


if __name__ == "__main__":
    main()

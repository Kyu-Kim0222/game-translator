"""T0.3a 검증: 합성 이미지마다 정답 파일이 있고, 정답 상자가 실제 글자 위치와 맞는지 확인한다.

실행: python tests/test_synthetic_fixtures.py  (pytest로도 돌아간다)
"""
import json
from pathlib import Path

from PIL import Image, ImageChops

DIR = Path(__file__).parent / "fixtures" / "synthetic"


def load_all():
    return [(p, json.loads(p.read_text(encoding="utf-8"))) for p in sorted(DIR.glob("*.json"))]


def test_every_image_has_truth_and_boxes_cover_text():
    items = load_all()
    assert len(items) >= 10, "합성 이미지가 10장 이상 있어야 한다"
    for path, truth in items:
        img = Image.open(DIR / truth["image"]).convert("RGB")
        bg = img.getpixel((0, 0))
        for line in truth["lines"]:
            l, t, r, b = line["box"]
            assert 0 <= l < r <= img.width and 0 <= t < b <= img.height, f"{path.name}: 상자가 이미지 밖"
            # 상자 안에 배경색이 아닌 픽셀(=글자)이 있어야 한다
            crop = img.crop((l, t, r, b))
            has_text = ImageChops.difference(crop, Image.new("RGB", crop.size, bg)).getbbox() is not None
            assert has_text, f"{path.name}: '{line['text']}' 상자 안에 글자가 없음"


def test_mixed_images_contain_korean_and_english():
    langs = {l["lang"] for p, t in load_all() if p.name.startswith("mixed") for l in t["lines"]}
    assert {"ko", "en"} <= langs, "한국어 섞인 이미지(T1.3용)에 한국어와 영어 줄이 모두 있어야 한다"


if __name__ == "__main__":
    test_every_image_has_truth_and_boxes_cover_text()
    test_mixed_images_contain_korean_and_english()
    print("통과")

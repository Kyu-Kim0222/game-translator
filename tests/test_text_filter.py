"""T1.3 검증: 한글 섞인 fixture에서 한글 줄이 번역 대상에 없는지 확인한다.

실행: python tests/test_text_filter.py
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.ocr import read_lines  # noqa: E402
from src.text_filter import lines_to_translate, needs_translation  # noqa: E402

DIR = Path(__file__).parent / "fixtures" / "synthetic"


def test_rules():
    assert needs_translation("Deal 9 damage.")
    assert needs_translation("- Boss Guide")
    assert not needs_translation("상인: 오늘은 특별한 물건이 있어.")
    assert not needs_translation("타격")
    assert not needs_translation("120")
    assert not needs_translation("16 / 64")
    assert not needs_translation("Eł")  # OCR이 한글을 잘못 읽은 부스러기
    assert not needs_translation("THDI")  # 아이콘을 글자로 잘못 읽은 것 (Kyu F10 신고)
    assert not needs_translation("HP")
    assert needs_translation("START")


def test_mixed_fixtures_keep_only_english():
    expected = {"mixed_01": ["Buy 3 potions for 50 gold."], "mixed_02": ["Deal 9 damage."]}
    for name, want in expected.items():
        got = [l["text"] for l in lines_to_translate(read_lines(Image.open(DIR / f"{name}.png")))]
        assert got == want, f"{name}: {got}"


if __name__ == "__main__":
    test_rules()
    test_mixed_fixtures_keep_only_english()
    print("통과")

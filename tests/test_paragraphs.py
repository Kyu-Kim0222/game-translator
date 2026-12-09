"""T1.3b 검증: 화면에서 여러 줄로 나뉜 문장이 한 문단으로 묶이는지 확인한다.

실행: python tests/test_paragraphs.py
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.ocr import read_lines  # noqa: E402
from src.paragraphs import group_paragraphs  # noqa: E402
from src.text_filter import lines_to_translate  # noqa: E402

DIR = Path(__file__).parent / "fixtures" / "minecraft"

# (화면, 한 덩어리로 묶여야 하는 문장, 따로 남아야 하는 제목·메뉴)
CASES = [
    ("quest_storage.png", "Place it by your chest, plug in the terminal", ["Storage, Simplified", "Tasks", "Rewards"]),
    ("guidebook_battlecry.png", "Careful, you only get this book once, there is no way to craft it back!", ["Welcome to Battlecry!"]),
    ("guidebook_sleep.png", "Killing the innocent & bad sleep will make you go insane, but quality food", ["Sleep", "Sanity"]),
    ("book_written_page.png", "I love you so much that i remember your entire routine", ["Sign", "Done"]),
    ("questbook_01.png", None, ["SCHOOL OF MAGIC", "COZY LIFE", "ENCYCLOPEDIA"]),
    # 퀘스트 챕터 목록: 제목이 줄마다 하나씩이라 하나로 묶이면 안 된다 (Kyu F10 신고)
    ("homestead_chapters.png", None, ["The First Sprout", "The Heart of The Homestead", "Whispers of the Wilds",
                                      "Seasoned and Settled", "Bread 'n' Butter", "Echoes of the Void"]),
]


def test_paragraphs():
    for image, joined, alone in CASES:
        texts = [p["text"] for p in group_paragraphs(lines_to_translate(read_lines(Image.open(DIR / image))))]
        if joined:
            assert any(t.startswith(joined) for t in texts), f"{image}: '{joined}…'가 한 문단이 아님 → {texts}"
        for title in alone:
            assert title in texts, f"{image}: '{title}'이(가) 다른 줄과 붙음 → {texts}"


if __name__ == "__main__":
    test_paragraphs()
    print("통과")

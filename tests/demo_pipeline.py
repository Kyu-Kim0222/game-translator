"""지금까지 만든 단계(글자 읽기 → 한국어 걸러내기 → 문단 묶기 → 번역)를 이미지 한 장에 차례로 돌려 본다.

실행: python tests/demo_pipeline.py tests/fixtures/minecraft/quest_storage.png minecraft
(마지막 단어는 profiles/ 안의 게임 프로필 이름. 빼면 프로필 없이 번역한다)
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.ocr import read_lines  # noqa: E402
from src.paragraphs import group_paragraphs  # noqa: E402
from src.text_filter import lines_to_translate  # noqa: E402
from src.translator import load_profile, translate  # noqa: E402

profile = load_profile(sys.argv[2]) if len(sys.argv) > 2 else None
for line in group_paragraphs(lines_to_translate(read_lines(Image.open(sys.argv[1])))):
    print(f"{line['text']}\n  → {translate(line['text'], profile)}")

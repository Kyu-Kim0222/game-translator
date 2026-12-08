"""T1.2 검증: 합성 이미지에서 OCR이 정답 글자를 얼마나 읽는지 채점한다.

정답 줄의 90% 이상이 각각 90% 이상 비슷하게 읽히면 그 이미지는 "성공".
합성 이미지(fixtures/synthetic)와 실제 스크린샷(fixtures/<게임>)을 모두 채점한다.
원문은 영어만 지원하므로(spec 목표 1) 한국어 줄은 채점하지 않는다.
줄 앞 장식용 대시(-, —, –, _)는 같은 글자로 본다.
spec 성공 기준(10장 중 8장)에 맞춰 성공률 80% 이상이면 통과.
실행: python tests/test_ocr.py
"""
import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.ocr import read_lines  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def similar(a, b):
    dash = lambda x: re.sub("[—–_]", "-", x)
    return SequenceMatcher(None, dash(a), dash(b)).ratio()


def score():
    results = []
    for path in sorted(FIXTURES.glob("*/*.json")):
        truth = json.loads(path.read_text(encoding="utf-8"))
        read = [l["text"] for l in read_lines(Image.open(path.parent / truth["image"]))]
        best = [max((similar(t["text"], r) for r in read), default=0) for t in truth["lines"] if t["lang"] != "ko"]
        found = sum(b >= 0.9 for b in best) / len(best)
        results.append((f"{path.parent.name}/{truth['image']}", found >= 0.9, found, read))
    return results


def test_ocr_reads_most_images():
    results = score()
    ok = sum(1 for _, passed, _, _ in results if passed)
    assert ok / len(results) >= 0.8, f"OCR 성공 {ok}/{len(results)}장 (80% 미만)"


if __name__ == "__main__":
    results = score()
    for name, passed, found, read in results:
        print(f"{'성공' if passed else '실패'}  {name:30} 제대로 읽은 줄 {found:.0%}  읽은 글자: {read}")
    ok = sum(1 for r in results if r[1])
    print(f"\n성공 {ok}/{len(results)}장 → {'통과' if ok / len(results) >= 0.8 else '불합격'}")

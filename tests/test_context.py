"""T2.3 검증 (FR-5): 대사가 한 줄씩 이어질 때 앞 번역을 참고로 주면 같은 화자의 말투(반말)가 유지되는지 확인한다.

맥락 없이 번역하면 "앉으세요"처럼 존댓말로 바뀌던 문장이 있었다.
준비: Ollama가 켜져 있고 exaone3.5:7.8b 모델을 받아 둔 상태
실행: python tests/test_context.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src import translator  # noqa: E402

LINES = [
    "Old man: You came back, boy. I thought you were gone for good.",
    "Old man: Sit down. I have something to tell you.",
    "Old man: Your father... he did not die in the war.",
]
POLITE = ("세요", "습니다", "어요", "해요", "에요")


def test_same_speaker_keeps_casual_speech():
    profile = translator.load_profile("general")
    previous, results = [], []
    for line in LINES:
        ko = translator.translate(line, profile, tuple(previous[-2:]))
        previous.append(f"{line} → {ko}")
        results.append(ko)
        print(f"{line}\n  → {ko}")
    polite = [ko for ko in results if any(ending in ko for ending in POLITE)]
    assert not polite, f"같은 화자(반말)인데 존댓말로 바뀐 번역: {polite}"


if __name__ == "__main__":
    test_same_speaker_keeps_casual_speech()
    print("통과")

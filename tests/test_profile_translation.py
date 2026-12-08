"""T2.1~T2.2 검증: 게임 프로필이 읽히고, 용어집 단어가 번역에 그대로 쓰이는지 확인한다.

준비: Ollama가 켜져 있고 exaone3.5:7.8b 모델을 받아 둔 상태
실행: python tests/test_profile_translation.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.translator import load_profile, translate  # noqa: E402

# (프로필, 영어, 번역에 꼭 들어가야 하는 용어집 단어들)
CASES = [
    ("minecraft", "Place it by your chest, plug in the terminal, and enjoy some simple storage!", ["상자"]),
    ("minecraft", "Time to make a crafting table with the pebbles you just obtained.", ["제작대"]),
    ("minecraft", "Hops grow downward! Plant them on the underside of any solid block.", ["홉", "블록"]),
    ("minecraft", "1 Loot Chest", ["전리품 상자"]),
    ("slay_the_spire", "Gain 5 Block.", ["방어도"]),
    ("slay_the_spire", "Deal 8 damage. Apply 2 Vulnerable.", ["피해", "취약"]),
    ("slay_the_spire", "Gain 8 Block. Draw 1 card.", ["방어도"]),
    ("slay_the_spire", "Exhaust. Whenever you play a card this turn, gain 2 Block.", ["소멸", "방어도"]),
]


def test_profiles_load():
    for name in ("minecraft", "slay_the_spire"):
        p = load_profile(name)
        assert p["game"] and p["glossary"], f"{name} 프로필이 비어 있음"


def test_glossary_terms_used():
    failed = []
    for name, en, terms in CASES:
        ko = translate(en, load_profile(name))
        ok = all(t in ko for t in terms)
        print(f"{'O' if ok else 'X'} {en}\n    → {ko}")
        if not ok:
            failed.append(en)
    print(f"용어집 지킴 {len(CASES) - len(failed)}/{len(CASES)}")
    assert not failed, f"용어집 단어가 빠진 번역: {failed}"


if __name__ == "__main__":
    test_profiles_load()
    test_glossary_terms_used()
    print("통과")

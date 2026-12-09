"""FR-15 검증: 가짜 모드팩을 미리 번역한 뒤, 화면에서 읽은 모양의 글자(색 코드 빠짐, OCR 문장부호 실수)로
찾으면 모델을 다시 부르지 않고 미리 번역한 결과가 나오는지 확인한다. 모드 파일은 읽기만 하는지도 확인한다.

준비: Ollama가 켜져 있고 exaone3.5:7.8b 모델을 받아 둔 상태
실행: python tests/test_modpack.py
"""
import json
import sys
import tempfile
import threading
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src import cache, translator  # noqa: E402
from src.pretranslate import pretranslate  # noqa: E402


def make_pack(base: Path):
    (base / "mods").mkdir(parents=True)
    lang = {"quest.desc": "Place it by your chest, plug in the terminal, and enjoy some simple storage!",
            "quest.hops": "§aHops grow downward!§r Plant them on the underside of any solid block.",
            "item.ingot": "Iron Ingot", "placeholder": "%s", "tooltip.nutrients": "Nutrients: %s"}
    with zipfile.ZipFile(base / "mods" / "test-mod.jar", "w") as z:
        z.writestr("assets/testmod/lang/en_us.json", json.dumps(lang))


def test_pretranslate_then_lookup():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cache.DB = tmp / "cache.sqlite"  # 시험용 캐시 (실제 캐시는 건드리지 않는다)
        make_pack(tmp / "pack")
        jar = tmp / "pack" / "mods" / "test-mod.jar"
        before = jar.read_bytes()
        profile = translator.load_profile("minecraft")

        done, total = pretranslate(tmp / "pack", profile, lambda d, t: None, threading.Event())
        assert total == 4, f"번역할 문장은 4개여야 함 (%s만 있는 것 제외): {total}"
        assert jar.read_bytes() == before, "모드 파일이 바뀌었음"

        calls, original = [], translator._ask
        translator._ask = lambda prompt: calls.append(prompt) or original(prompt)
        try:
            # 화면에서 읽은 모양: 색 코드 없음, OCR이 문장부호를 잘못 읽음("terminal.,")
            for seen in ["Place it by your chest, plug in the terminal., and enjoy some simple storage!",
                         "Hops grow downward! Plant them on the underside of any solid block."]:
                ko = cache.translate_cached(seen, profile)
                print(f"{seen}\n  → {ko}")
                assert ko, "미리 번역한 결과가 비어 있음"
        finally:
            translator._ask = original
        assert not calls, f"미리 번역했는데 모델을 다시 불렀음 ({len(calls)}회)"

        # 빈칸(%s)이 있는 문장: 화면에는 값이 채워져 나온다. 틀은 미리 번역한 것을 쓰고 빈칸 값만 채운다.
        ko = cache.translate_cached("Nutrients: Vegetable (1.5%)", profile)
        print(f"Nutrients: Vegetable (1.5%)\n  → {ko}")
        assert ko and "%s" not in ko and "1.5%" in ko, f"빈칸 채우기 실패: {ko}"

        again, _ = pretranslate(tmp / "pack", profile, lambda d, t: None, threading.Event())
        assert again == 0, "두 번째 실행은 이미 한 문장을 건너뛰어야 함"


if __name__ == "__main__":
    test_pretranslate_then_lookup()
    print("통과")

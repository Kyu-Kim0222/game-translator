"""T2.4 검증: 같은 문장을 두 번째 번역할 때 모델 호출이 0회인지 확인한다.

준비: Ollama가 켜져 있고 exaone3.5:7.8b 모델을 받아 둔 상태
실행: python tests/test_cache.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src import cache, translator  # noqa: E402


def test_second_time_uses_cache():
    calls = []
    original = translator._ask

    def counting_ask(prompt):
        calls.append(prompt)
        return original(prompt)

    translator._ask = counting_ask
    try:
        profile = translator.load_profile("minecraft")
        text = f"Cache test {time.time()}: open the chest."  # 매번 새 문장이라 첫 번째는 반드시 모델을 부른다
        first = cache.translate_cached(text, profile)
        n_first = len(calls)
        start = time.time()
        second = cache.translate_cached(text, profile)
        took = time.time() - start
    finally:
        translator._ask = original

    print(f"첫 번째: 모델 호출 {n_first}회 / 두 번째: 모델 호출 {len(calls) - n_first}회, {took * 1000:.0f}ms")
    assert n_first >= 1 and len(calls) == n_first, "두 번째 번역에서 모델을 다시 불렀음"
    assert first == second
    assert took < 0.5, "캐시된 문장은 0.5초 안에 나와야 함 (spec NFR-2)"


if __name__ == "__main__":
    test_second_time_uses_cache()
    print("통과")

"""T1.4 검증: 문장 5개를 번역해 출력하고, 이 PC 밖으로 나간 네트워크 연결이 0회인지 확인한다.

준비: Ollama가 켜져 있고 exaone3.5:7.8b 모델을 받아 둔 상태
실행: python tests/test_translator.py
"""
import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.translator import translate  # noqa: E402

SENTENCES = [
    "Deal 6 damage.",
    "Place a Storage Terminal on an Inventory Connector.",
    "Careful, you only get this book once, there is no way to craft it back!",
    "Merchant: Need anything? I have rare goods today.",
    "You haven't been lucky with mining these days...",
]
LOCAL = {"localhost", "127.0.0.1", "::1"}


def test_translate_five_sentences_locally():
    # 모든 네트워크 연결을 기록한다
    hosts, original = [], socket.create_connection

    def record(address, *args, **kwargs):
        hosts.append(address[0])
        return original(address, *args, **kwargs)

    socket.create_connection = record
    try:
        results = [(s, translate(s)) for s in SENTENCES]
    finally:
        socket.create_connection = original

    for en, ko in results:
        print(f"{en}\n  → {ko}")
        assert ko and ko != en, f"번역 결과가 비었거나 원문 그대로: {en}"
    outside = [h for h in hosts if h not in LOCAL]
    print(f"네트워크 연결 {len(hosts)}회, 그중 PC 밖으로 나간 연결 {len(outside)}회")
    assert not outside, f"외부로 나간 연결: {outside}"


if __name__ == "__main__":
    test_translate_five_sentences_locally()
    print("통과")

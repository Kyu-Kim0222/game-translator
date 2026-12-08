"""T0.5: 여러 로컬 번역 모델에 같은 문장 20개를 번역시켜 비교표를 만든다.

준비: Ollama 설치 후 비교할 모델을 받아 둔다 (예: ollama pull qwen3.5:4b)
실행: python tests/compare_models.py qwen3.5:4b translategemma:4b exaone3.5:7.8b
결과: tests/model_compare_result.md (사람이 읽고 번역 품질을 판단한다)

Ollama는 이 PC 안(localhost)에서만 돈다. 외부 서버로 아무것도 보내지 않는다.
"""
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
OLLAMA = "http://localhost:11434/api/generate"
PROMPT = """너는 게임 번역가다. 아래 영어 게임 문장을 한국어로 번역해라.
{game}
- 게임하는 사람이 바로 이해되는 자연스러운 한국어 (직역보다 의역)
- 숫자는 그대로 둔다
- 번역문만 출력한다. 설명은 쓰지 않는다.

영어: {text}
한국어:"""


def translate(model, text, game=""):
    body = {"model": model, "prompt": PROMPT.format(text=text, game=game), "stream": False, "think": False,
            "options": {"temperature": 0}}
    req = urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        resp = urllib.request.urlopen(req, timeout=300)
    except urllib.error.HTTPError as e:
        if b"think" not in e.read():
            raise
        # 생각(think) 기능이 없는 모델은 그 옵션 없이 다시 보낸다
        del body["think"]
        req = urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"})
        resp = urllib.request.urlopen(req, timeout=300)
    return json.loads(resp.read())["response"].strip()


def main(models):
    lines = (HERE / "fixtures" / "sentences_en.txt").read_text(encoding="utf-8").splitlines()
    sentences, game = [], ""  # (문장, 그 문장의 게임 정보)
    for l in lines:
        if l.startswith("@"):
            game = l[1:].strip()
        elif l.strip() and not l.startswith("#"):
            sentences.append((l, game))
    rows, speed = [], {}
    for model in models:
        translate(model, "Hello.")  # 모델을 그래픽카드에 올리는 첫 호출은 시간에서 뺀다
        start = time.time()
        rows.append([translate(model, s, g).replace("\n", " ") for s, g in sentences])
        speed[model] = (time.time() - start) / len(sentences)
        print(f"{model}: 문장당 평균 {speed[model]:.2f}초")

    out = ["# 모델 비교 결과 (T0.5)", "", "| 모델 | 문장당 평균 시간 |", "|---|---|"]
    out += [f"| {m} | {speed[m]:.2f}초 |" for m in models]
    out += ["", "| 영어 | " + " | ".join(models) + " |", "|---" * (len(models) + 1) + "|"]
    for i, (s, _) in enumerate(sentences):
        out.append(f"| {s} | " + " | ".join(r[i].replace("|", "/") for r in rows) + " |")
    (HERE / "model_compare_result.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("결과 →", HERE / "model_compare_result.md")


if __name__ == "__main__":
    main(sys.argv[1:])

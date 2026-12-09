"""영어 문장을 이 PC 안의 로컬 모델(Ollama)로 한국어 번역한다.

T1.4: 기본 번역. T2.1~T2.2: 게임 프로필(profiles/<게임>.json)과 용어집을 번역 요청에 넣는다.
Ollama는 이 PC(localhost)에서만 돈다. 외부 서버로 아무것도 보내지 않는다.
모델 선택 이유: docs/decisions/0003-local-model.md
"""
import json
import re
import urllib.request
from pathlib import Path

OLLAMA = "http://127.0.0.1:11434/api/generate"
MODEL = "exaone3.5:7.8b"
PROFILES = Path(__file__).parent.parent / "profiles"
PROMPT = """너는 게임 번역가다. 아래 영어 게임 문장을 한국어로 번역해라.
{profile}- 게임하는 사람이 바로 이해되는 자연스러운 한국어 (직역보다 의역)
- 원문은 화면 글자 인식(OCR)으로 읽은 것이라 오타가 있을 수 있다 (예: Flant → Plant, 5TART → START). 문맥으로 바로잡아 번역한다.
- 짧은 제목·메뉴·버튼은 짧은 명사로 번역한다. 원문에 없는 내용을 지어내지 않는다.
- 모드팩·모드 이름 같은 고유명사와 코드·태그(<p>, color="..." 등)는 번역하지 않고 그대로 둔다.
- 숫자와 자리표시(%s, %d, {{0}} 같은 것)는 그대로 둔다
- 번역문 한 줄만 출력한다. 설명·예시·질문은 쓰지 않는다.

영어: {text}
한국어:"""


def load_profile(name: str) -> dict:
    """profiles/<name>.json 을 읽는다. 내용: game, genre, style, glossary(영어 → 한국어), examples(선택, 번역 예시)"""
    return json.loads((PROFILES / f"{name}.json").read_text(encoding="utf-8"))


def _used_terms(profile, text):
    """문장에 실제로 나오는 용어집 단어만 고른다 (프롬프트가 짧을수록 빠르고, 작은 모델이 덜 헷갈린다)"""
    if not profile:
        return {}
    return {en: ko for en, ko in profile["glossary"].items()
            if re.search(rf"\b{re.escape(en)}", text, re.IGNORECASE)}


def _profile_lines(profile, used):
    if not profile:
        return ""
    lines = f"- 게임: {profile['game']} ({profile['genre']})\n- 말투: {profile['style']}\n"
    if used:
        lines += "- 용어집 (반드시 이 번역어를 쓴다): " + ", ".join(f"{en} → {ko}" for en, ko in used.items()) + "\n"
    # 좋은 번역 예시를 몇 개 보여 주면 작은 모델도 말투와 용어를 더 잘 따른다
    for ex in profile.get("examples", []):
        # "A → B" 모양으로 보여 주면 모델이 화살표까지 따라 써서, 영어/한국어 쌍으로 보여 준다
        lines += f"- 예시) 영어: {ex['en']} / 한국어: {ex['ko']}\n"
    return lines


def _ask(prompt):
    body = {"model": MODEL, "prompt": prompt, "stream": False, "options": {"temperature": 0}}
    req = urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        answer = json.loads(resp.read())["response"].strip()
    # 원문은 한 문단(한 줄)이므로 번역도 첫 줄만 쓴다. 작은 모델이 뒤에 덧붙이는 설명·예시를 잘라낸다.
    first = next((l for l in answer.splitlines() if l.strip()), "")
    return first.removeprefix("한국어:").strip()


def translate(text: str, profile: dict | None = None, context=()) -> str:
    """context: 앞 문장들 (FR-5). "영어 → 한국어" 모양이면 앞 번역의 말투를 이어 간다. 참고로만 쓰고 번역하지 않는다."""
    used = _used_terms(profile, text)
    lines = _profile_lines(profile, used)
    if context:
        lines += ("- 참고용 앞 문장 (번역하지 말 것. 같은 화자면 반말/존댓말과 호칭을 앞 번역과 똑같이 맞춘다): "
                  + " / ".join(context) + "\n")
    result = _ask(PROMPT.format(profile=lines, text=text))
    # 모델이 용어집 단어를 빼먹으면, 원문의 그 단어 바로 뒤에 번역어를 붙여 보여 주고 한 번만 다시 번역한다
    # (예: "Exhaust(소멸). Whenever…"). 작은 모델도 바로 옆에 있는 번역어는 잘 따른다.
    missing = {en: ko for en, ko in used.items() if ko not in result}
    if missing:
        hinted = text
        for en, ko in missing.items():
            hinted = re.sub(rf"\b({re.escape(en)})", rf"\1({ko})", hinted, count=1, flags=re.IGNORECASE)
        lines += f"- 주의: 번역문에 다음 단어를 반드시 그대로 넣는다: {', '.join(missing.values())}\n"
        result = _ask(PROMPT.format(profile=lines, text=hinted))
    # 번역이 원문보다 훨씬 길면 번역이 아니라 모델의 설명·헛소리다 (예: "Rogue" → "만약 특정 아이템이라면…").
    # 이런 결과는 화면에 띄우지 않도록 빈 문자열로 돌려준다.
    if len(result) > max(3 * len(text), len(text) + 30):
        return ""
    # 원문에 없던 화살표는 번역이 아니라 "원문 → 번역" 모양의 설명이다 (예: "THDI → 티에이디아이")
    if any(arrow in result and arrow not in text for arrow in ("→", "->")):
        return ""
    return result

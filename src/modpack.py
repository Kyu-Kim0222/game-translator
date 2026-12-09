"""FR-15: 마인크래프트 모드팩의 영어 문장을 미리 번역해 둔다.

- 모드 파일(mods/*.jar)과 모드팩 폴더 안의 언어 파일(en_us.json)을 **읽기만** 한다. 아무것도 쓰거나 고치지 않는다 (CLAUDE.md 제약).
- 읽은 문장을 로컬 모델로 번역해 캐시(cache.sqlite의 pre 표)에 넣어 둔다. 중간에 꺼도 다음에 이어서 한다.
- 게임 중에는 화면에서 읽은 글자를 "정리한 모양"(소문자, 색 코드·문장부호 뺌)으로 바꿔 미리 번역한 문장과 맞춰 본다.
"""
import json
import re
import zipfile
from pathlib import Path

LANG_IN_JAR = re.compile(r"^assets/[^/]+/lang/en_us\.json$", re.IGNORECASE)
COLOR_CODE = re.compile(r"§.")  # 마인크래프트 글자색 코드 (예: §a초록)
NOT_WORD = re.compile(r"[^0-9a-z]+")
# 게임이 나중에 값을 채우는 자리표시 (예: "Nutrients: %s", "%1$s", "%.1f", "{0}")
PLACEHOLDER = re.compile(r"%(?:\d+\$)?[-.\d]*[sdf]|\{\d+\}")


def normalize(text: str) -> str:
    """화면 글자와 파일 글자를 맞춰 보기 위한 모양: 색 코드·문장부호·띄어쓰기를 빼고 소문자로."""
    return NOT_WORD.sub("", COLOR_CODE.sub("", text).lower())


def has_placeholder(text: str) -> bool:
    return bool(PLACEHOLDER.search(text))


def template_regex(en: str):
    """자리표시가 있는 영어 문장을 화면 글자와 맞춰 볼 수 있는 모양으로 바꾼다.
    대소문자·띄어쓰기 차이는 무시하고, 자리표시 자리는 아무 글자나 받는다. 예: "Nutrients: %s" → Nutrients:\s*(.+?)"""
    parts = PLACEHOLDER.split(COLOR_CODE.sub("", en).strip())
    literal = [r"\s*".join(map(re.escape, part.split())) for part in parts]
    return re.compile(r"^\s*" + r"\s*(.+?)\s*".join(literal) + r"\s*$", re.IGNORECASE)


def fill_template(ko: str, values):
    """한국어 번역 틀의 자리표시를 값으로 채운다. "%2$s"처럼 번호가 있으면 그 번호의 값을, 없으면 순서대로.
    자리표시 개수가 안 맞으면 None (번역 틀이 망가진 것이므로 쓰지 않는다)."""
    slots = list(PLACEHOLDER.finditer(ko))
    if len(slots) != len(values):
        return None
    result, last = [], 0
    for i, slot in enumerate(slots):
        number = re.match(r"%(\d+)\$", slot.group())
        value = values[int(number.group(1)) - 1] if number and int(number.group(1)) <= len(values) else values[i]
        result += [ko[last:slot.start()], value]
        last = slot.end()
    return "".join(result) + ko[last:]


def _strings_from_json(raw: bytes):
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return []  # 주석이 들어간 파일 등 읽을 수 없는 파일은 건너뛴다
    return [v for v in data.values() if isinstance(v, str)] if isinstance(data, dict) else []


def read_english(instance: Path):
    """모드팩 폴더에서 영어 문장을 모두 읽는다. 겹치는 문장은 하나로."""
    texts = []
    for jar in (instance / "mods").glob("*.jar"):
        try:
            with zipfile.ZipFile(jar) as z:
                for name in z.namelist():
                    if LANG_IN_JAR.match(name):
                        texts += _strings_from_json(z.read(name))
        except zipfile.BadZipFile:
            continue
    for path in instance.rglob("en_us.json"):  # kubejs, 리소스팩, 퀘스트 언어 파일 등
        if "mods" not in path.parts:
            texts += _strings_from_json(path.read_bytes())
    seen, result = set(), []
    for t in texts:
        clean = COLOR_CODE.sub("", t).strip()
        key = normalize(clean)
        # 글자가 2개 미만이거나 %s 같은 자리표시만 있는 문장은 번역할 필요가 없다
        if len(re.findall(r"[A-Za-z]", clean)) >= 2 and key and key not in seen:
            seen.add(key)
            result.append(clean)
    return result


def default_folder():
    """CurseForge 모드팩이 보통 있는 곳. 없으면 내 문서."""
    path = Path.home() / "curseforge" / "minecraft" / "Instances"
    return path if path.exists() else Path.home()

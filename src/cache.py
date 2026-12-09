"""T2.4: 한 번 번역한 문장은 저장해 두고, 다시 나오면 모델을 부르지 않고 바로 꺼낸다 (FR-7).

캐시 열쇠 = (모델, 번역 지시문, 게임 프로필 전체, 원문).
용어집이나 프로필을 고치면 열쇠가 바뀌어서 예전 번역을 쓰지 않는다.
FR-15: 모드팩에서 미리 번역한 문장(pre 표)은 "정리한 모양"(modpack.normalize)으로 찾는다.
저장 위치: %LOCALAPPDATA%\\game-translator\\cache.sqlite (게임 폴더에는 아무것도 쓰지 않는다)
"""
import hashlib
import json
import os
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from src import translator
from src.modpack import fill_template, has_placeholder, normalize, template_regex

DB = Path(os.environ["LOCALAPPDATA"]) / "game-translator" / "cache.sqlite"


@contextmanager
def _connect():
    """캐시 파일을 열고, 끝나면 저장한 뒤 닫는다."""
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB, timeout=30)
    try:
        con.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, ko TEXT)")
        con.execute("CREATE TABLE IF NOT EXISTS pre (norm TEXT PRIMARY KEY, en TEXT, ko TEXT)")
        yield con
        con.commit()
    finally:
        con.close()


def _key(text, profile):
    raw = json.dumps([translator.MODEL, translator.PROMPT, profile, text], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def translate_cached(text: str, profile: dict | None = None, context=()) -> str:
    """같은 원문은 저장해 둔 번역을 쓴다. context(주변 문장)는 처음 번역할 때만 참고하고 열쇠에는 넣지 않는다."""
    key = _key(text, profile)
    with _connect() as con:
        row = con.execute("SELECT ko FROM cache WHERE key = ?", (key,)).fetchone()
        if not row:  # 모드팩에서 미리 번역해 둔 문장인지 본다
            row = con.execute("SELECT ko FROM pre WHERE norm = ?", (normalize(text),)).fetchone()
    if row:
        return row[0]
    filled = _from_template(text, profile)
    if filled:
        return filled
    ko = translator.translate(text, profile, context)
    with _connect() as con:
        con.execute("INSERT OR REPLACE INTO cache VALUES (?, ?)", (key, ko))
    return ko


_templates = {"count": -1, "items": []}


def _from_template(text, profile):
    """미리 번역한 문장 중 "Nutrients: %s"처럼 빈칸이 있는 것과 맞으면, 빈칸의 값만 채워 돌려준다.
    빈칸 값에 영어가 있으면 그것도 번역한다 (예: Vegetable → 채소). 맞는 것이 없으면 None."""
    with _connect() as con:
        count = con.execute("SELECT COUNT(*) FROM pre").fetchone()[0]
        if count != _templates["count"]:  # 미리 번역이 늘었을 때만 다시 읽는다
            rows = con.execute("SELECT en, ko FROM pre").fetchall()
            _templates["items"] = [(template_regex(en), ko) for en, ko in rows if has_placeholder(en)]
            _templates["count"] = count
    for pattern, ko in _templates["items"]:
        match = pattern.match(text)
        if match:
            values = [translate_cached(v, profile) if re.search(r"[A-Za-z]{2}", v) else v for v in match.groups()]
            return fill_template(ko, values)
    return None


def pretranslated_norms():
    """이미 미리 번역한 문장들 (이어서 할 때 건너뛰려고)."""
    with _connect() as con:
        return {row[0] for row in con.execute("SELECT norm FROM pre")}


def save_pretranslation(en: str, ko: str):
    with _connect() as con:
        con.execute("INSERT OR REPLACE INTO pre VALUES (?, ?, ?)", (normalize(en), en, ko))

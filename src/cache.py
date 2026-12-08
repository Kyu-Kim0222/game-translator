"""T2.4: 한 번 번역한 문장은 저장해 두고, 다시 나오면 모델을 부르지 않고 바로 꺼낸다 (FR-7).

캐시 열쇠 = (모델, 번역 지시문, 게임 프로필 전체, 원문).
용어집이나 프로필을 고치면 열쇠가 바뀌어서 예전 번역을 쓰지 않는다.
저장 위치: %LOCALAPPDATA%\\game-translator\\cache.sqlite (게임 폴더에는 아무것도 쓰지 않는다)
"""
import hashlib
import json
import os
import sqlite3
from pathlib import Path

from src import translator

DB = Path(os.environ["LOCALAPPDATA"]) / "game-translator" / "cache.sqlite"


def _connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, ko TEXT)")
    return con


def _key(text, profile):
    raw = json.dumps([translator.MODEL, translator.PROMPT, profile, text], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def translate_cached(text: str, profile: dict | None = None) -> str:
    key = _key(text, profile)
    with _connect() as con:
        row = con.execute("SELECT ko FROM cache WHERE key = ?", (key,)).fetchone()
    if row:
        return row[0]
    ko = translator.translate(text, profile)
    with _connect() as con:
        con.execute("INSERT OR REPLACE INTO cache VALUES (?, ?)", (key, ko))
    return ko

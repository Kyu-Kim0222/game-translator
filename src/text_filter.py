"""T1.3: 번역할 필요가 없는 줄(한국어, 숫자·기호만 있는 줄)을 걸러낸다.

원문은 영어만 지원하므로(spec 목표 1) "영어 단어가 있는 줄"만 번역 대상으로 남긴다.
OCR은 한글을 읽지 못하고 'Eł', ' .' 같은 부스러기로 읽기 때문에,
영어 알파벳이 2개 이상 없으면 번역하지 않는다.
"HP", "XP", "THDI"처럼 대문자 4글자 이하 한 단어도 번역하지 않는다. 줄임말이거나 아이콘을 글자로 잘못 읽은 것이다.
"""
import re

LATIN = re.compile(r"[A-Za-z]")
HANGUL = re.compile(r"[가-힣]")


def needs_translation(text: str) -> bool:
    latin = len(LATIN.findall(text))
    word = text.strip()
    if " " not in word and word.isupper() and latin <= 4:
        return False
    return latin >= 2 and latin > len(HANGUL.findall(text))


def lines_to_translate(lines):
    """OCR 결과 줄 목록에서 번역할 줄만 남긴다."""
    return [line for line in lines if needs_translation(line["text"])]

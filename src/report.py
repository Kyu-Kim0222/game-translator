"""T2.7 (FR-13): 번역이 이상한 화면을 폴더에 저장한다. 인터넷으로 보내지 않는다.

저장 위치: 문서\\게임번역기_문제저장\\<날짜-시각>\\
  original.png   번역하기 전 게임 화면
  translated.png 번역이 덮인 화면 (F10을 누른 순간)
  result.json    읽은 글자, 위치, 번역 결과, 게임 프로필 이름
친구가 이 폴더를 개발자에게 전달하면, 시험 화면으로 넣고 고친다.
"""
import json
import time
from pathlib import Path

import mss
from PIL import Image

FOLDER = Path.home() / "Documents" / "게임번역기_문제저장"


def save_report(last):
    """last: 마지막 F9 번역 기록 {"image", "rect", "profile", "results": [(문단, 번역), ...]}"""
    folder = FOLDER / time.strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True, exist_ok=True)
    last["image"].save(folder / "original.png")
    l, t, r, b = last["rect"]
    with mss.MSS() as sct:
        shot = sct.grab({"left": l, "top": t, "width": r - l, "height": b - t})
    Image.frombytes("RGB", shot.size, shot.rgb).save(folder / "translated.png")
    result = {
        "profile": last["profile"],
        "paragraphs": [{"text": p["text"], "box": list(p["box"]), "translation": ko} for p, ko in last["results"]],
    }
    (folder / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return folder

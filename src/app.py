"""번역기 실행 파일: 단축키 → 게임 창 캡처 → 글자 읽기 → 번역 → 게임 위에 표시.

실행: python -m src.app minecraft     (마지막 단어 = profiles/ 안의 게임 프로필. 빼면 general = 아무 게임)
사용: 게임 화면에서 F9 → 번역이 원문 위에 뜬다. 다시 F9 → 번역을 지운다.
      번역이 이상하면 번역이 떠 있는 상태에서 F10 → 문서\게임번역기_문제저장 폴더에 저장 (FR-13).
      끝내려면 이 창(터미널)에서 Ctrl+C.
"""
import ctypes
import os
import signal
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from ctypes import wintypes

os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"  # 캡처 좌표(실제 픽셀)와 창 좌표를 같게 맞춘다

from PySide6.QtCore import QObject, QTimer, Signal  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from src.capture import capture_foreground  # noqa: E402
from src.colors import box_colors  # noqa: E402
from src.ocr import read_lines  # noqa: E402
from src.overlay import Overlay  # noqa: E402
from src.paragraphs import group_paragraphs  # noqa: E402
from src.report import save_report  # noqa: E402
from src.text_filter import lines_to_translate  # noqa: E402
from src.cache import translate_cached  # noqa: E402
from src.translator import load_profile  # noqa: E402

VK_F9, VK_F10 = 0x78, 0x79
TRANSLATE, REPORT = 1, 2  # 단축키 번호
WM_HOTKEY = 0x0312


class Events(QObject):
    hotkey = Signal(int)  # 눌린 단축키 번호 (TRANSLATE 또는 REPORT)
    started = Signal(tuple)          # 게임 창 좌표
    translated = Signal(tuple, float, str, tuple, tuple)  # (원문 상자, 한 줄 높이, 한국어, 배경색, 글자색)
    status = Signal(str)


def listen_hotkey(events):
    """F9, F10을 전역 단축키로 등록한다. 게임이 맨 앞에 있어도 눌림을 받는다."""
    user32 = ctypes.windll.user32
    for key_id, vk, name in ((TRANSLATE, VK_F9, "F9"), (REPORT, VK_F10, "F10")):
        if not user32.RegisterHotKey(None, key_id, 0, vk):
            print(f"{name} 단축키를 등록하지 못했어요. 다른 프로그램이 쓰고 있을 수 있어요.")
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
        if msg.message == WM_HOTKEY:
            events.hotkey.emit(msg.wParam)


def run_pipeline(events, profile):
    """번역하고, 문제 저장(F10)에 쓸 기록을 돌려준다."""
    image, rect = capture_foreground()
    results = []
    events.started.emit(rect)
    events.status.emit("글자 읽는 중…")
    paragraphs = group_paragraphs(lines_to_translate(read_lines(image)), image)
    # 문단 4개를 동시에 번역 요청한다. 그래픽카드가 한꺼번에 처리해서 한 개씩보다 약 3배 빠르다.
    with ThreadPoolExecutor(4) as pool:
        jobs = {pool.submit(translate_cached, p["text"], profile): p for p in paragraphs}
        for i, job in enumerate(as_completed(jobs), 1):
            p = jobs[job]
            results.append((p, job.result()))
            if job.result():  # 번역이 실패(빈 문자열)하면 원문을 가리지 않고 그대로 둔다
                events.translated.emit(p["box"], p["line_height"], job.result(), *box_colors(image, p["box"]))
            events.status.emit(f"번역 중… {i}/{len(paragraphs)}" if i < len(paragraphs) else "")
    events.status.emit("")
    return {"image": image, "rect": rect, "profile": profile["game"], "results": results}


def main():
    profile = load_profile(sys.argv[1] if len(sys.argv) > 1 else "general")
    app = QApplication(sys.argv)
    signal.signal(signal.SIGINT, signal.SIG_DFL)  # 터미널에서 Ctrl+C로 끌 수 있게
    overlay, events = Overlay(), Events()
    busy = threading.Event()
    last = {}  # 마지막 번역 기록 (문제 저장용)

    def on_report():
        if not last or not overlay.isVisible():  # 번역이 떠 있을 때만 저장한다
            print("먼저 F9로 번역한 다음, 번역이 떠 있을 때 F10을 누르세요.")
            return
        folder = save_report(last)
        print("문제 저장:", folder)
        overlay.set_status("문제 저장 완료! (문서 폴더)")
        QTimer.singleShot(3000, lambda: overlay.set_status(""))

    def on_hotkey(key_id):
        if busy.is_set():
            return
        if key_id == REPORT:
            on_report()
            return
        if overlay.isVisible():  # 번역이 떠 있으면 지운다
            overlay.hide()
            return
        busy.set()

        def work():
            try:
                time.sleep(0.1)  # 단축키를 누른 순간의 화면이 안정되도록 잠깐 기다린다
                last.update(run_pipeline(events, profile))
            finally:
                busy.clear()
        threading.Thread(target=work, daemon=True).start()

    events.hotkey.connect(on_hotkey)
    events.started.connect(overlay.show_over)
    events.translated.connect(overlay.add)
    events.status.connect(overlay.set_status)
    threading.Thread(target=listen_hotkey, args=(events,), daemon=True).start()
    print(f"번역기 준비 완료 ({profile['game']}). 게임 화면에서 F9 = 번역, F10 = 문제 저장. 끝내려면 Ctrl+C.")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

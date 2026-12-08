"""번역기 실행 파일: 단축키 → 게임 창 캡처 → 글자 읽기 → 번역 → 게임 위에 표시.

실행: python -m src.app minecraft     (마지막 단어 = profiles/ 안의 게임 프로필. 빼면 general = 아무 게임)
사용: 게임 화면에서 F9 → 번역이 원문 위에 뜬다. 다시 F9 → 번역을 지운다.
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

from PySide6.QtCore import QObject, Signal  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from src.capture import capture_foreground  # noqa: E402
from src.colors import box_colors  # noqa: E402
from src.ocr import read_lines  # noqa: E402
from src.overlay import Overlay  # noqa: E402
from src.paragraphs import group_paragraphs  # noqa: E402
from src.text_filter import lines_to_translate  # noqa: E402
from src.cache import translate_cached  # noqa: E402
from src.translator import load_profile  # noqa: E402

VK_F9 = 0x78
WM_HOTKEY = 0x0312


class Events(QObject):
    hotkey = Signal()
    started = Signal(tuple)          # 게임 창 좌표
    translated = Signal(tuple, float, str, tuple, tuple)  # (원문 상자, 한 줄 높이, 한국어, 배경색, 글자색)
    status = Signal(str)


def listen_hotkey(events):
    """F9를 전역 단축키로 등록한다. 게임이 맨 앞에 있어도 눌림을 받는다."""
    user32 = ctypes.windll.user32
    if not user32.RegisterHotKey(None, 1, 0, VK_F9):
        print("F9 단축키를 등록하지 못했어요. 다른 프로그램이 쓰고 있을 수 있어요.")
        return
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
        if msg.message == WM_HOTKEY:
            events.hotkey.emit()


def run_pipeline(events, profile):
    image, rect = capture_foreground()
    events.started.emit(rect)
    events.status.emit("글자 읽는 중…")
    paragraphs = group_paragraphs(lines_to_translate(read_lines(image)), image)
    # 문단 4개를 동시에 번역 요청한다. 그래픽카드가 한꺼번에 처리해서 한 개씩보다 약 3배 빠르다.
    with ThreadPoolExecutor(4) as pool:
        jobs = {pool.submit(translate_cached, p["text"], profile): p for p in paragraphs}
        for i, job in enumerate(as_completed(jobs), 1):
            p = jobs[job]
            if job.result():  # 번역이 실패(빈 문자열)하면 원문을 가리지 않고 그대로 둔다
                events.translated.emit(p["box"], p["line_height"], job.result(), *box_colors(image, p["box"]))
            events.status.emit(f"번역 중… {i}/{len(paragraphs)}" if i < len(paragraphs) else "")
    events.status.emit("")


def main():
    profile = load_profile(sys.argv[1] if len(sys.argv) > 1 else "general")
    app = QApplication(sys.argv)
    signal.signal(signal.SIGINT, signal.SIG_DFL)  # 터미널에서 Ctrl+C로 끌 수 있게
    overlay, events = Overlay(), Events()
    busy = threading.Event()

    def on_hotkey():
        if busy.is_set():
            return
        if overlay.isVisible():  # 번역이 떠 있으면 지운다
            overlay.hide()
            return
        busy.set()

        def work():
            try:
                time.sleep(0.1)  # 단축키를 누른 순간의 화면이 안정되도록 잠깐 기다린다
                run_pipeline(events, profile)
            finally:
                busy.clear()
        threading.Thread(target=work, daemon=True).start()

    events.hotkey.connect(on_hotkey)
    events.started.connect(overlay.show_over)
    events.translated.connect(overlay.add)
    events.status.connect(overlay.set_status)
    threading.Thread(target=listen_hotkey, args=(events,), daemon=True).start()
    print(f"번역기 준비 완료 ({profile['game']}). 게임 화면에서 F9를 누르세요. 끝내려면 Ctrl+C.")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

"""뭐라노? 실행 파일: 게임 화면의 영어를 읽어 한국어 번역을 원문 위에 덮는다.

실행: python -m src.app   (설치 파일에서는 "뭐라노.exe")
- 작업 표시줄 오른쪽 아래의 비둘기 아이콘을 누르면 게임 고르기, 자동 번역 켜기/끄기, 끄기 메뉴가 나온다.
- F9  : 지금 화면 번역 / 번역 지우기
- Esc : 번역 중이면 멈추고, 떠 있는 번역을 지운다
- F7  : 번역할 영역을 마우스로 고르기 (FR-9). 영역을 정하면 그 안만 번역한다. 한 번 더 누르면 영역 해제
- F6 또는 비둘기 아이콘 왼쪽 클릭: 번역 켜기/끄기 (FR-16). 꺼져 있으면 아이콘이 회색
- 인터넷 브라우저 창에서는 위쪽 탭·주소창을 번역하지 않는다 (FR-18)
- 게임 고르기 "자동": 앞에 있는 창 제목을 보고 프로필을 고른다 (예: 제목에 Minecraft → 마인크래프트)
- 시작 방식 (FR-11): 직접 / 컴퓨터 켤 때 자동 / Steam 켤 때 같이
- F8  : 누르고 있는 동안 번역을 숨기고 원문 보기 (FR-6a)
- F10 : 번역이 이상할 때 화면과 결과를 문서\\뭐라노_문제저장 폴더에 저장 (FR-13)
- 자동 번역을 켜면 화면이 바뀐 뒤 멈출 때마다 알아서 번역한다 (FR-1)
- 메뉴 "모드팩 미리 번역하기": 마인크래프트 모드팩의 영어 문장을 미리 번역해 둔다 (FR-15, 모드 파일은 읽기만)
"""
import ctypes
import os
import sys
import threading
from collections import deque
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from ctypes import wintypes
from pathlib import Path

os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"  # 캡처 좌표(실제 픽셀)와 창 좌표를 같게 맞춘다

from PySide6.QtCore import QObject, QTimer, Signal  # noqa: E402
from PySide6.QtGui import QAction, QActionGroup  # noqa: E402
from PySide6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox, QSystemTrayIcon  # noqa: E402

from src import icons  # noqa: E402
from src import settings as config  # noqa: E402
from src import translator  # noqa: E402
from src.cache import translate_cached  # noqa: E402
from src import startup  # noqa: E402
from src.capture import capture_foreground, foreground_exe, foreground_title, top_margin  # noqa: E402
from src.colors import as_array, box_colors  # noqa: E402
from src.modpack import default_folder  # noqa: E402
from src.ocr import read_lines  # noqa: E402
from src.overlay import Overlay  # noqa: E402
from src.paragraphs import group_paragraphs  # noqa: E402
from src.pretranslate import pretranslate  # noqa: E402
from src.region_picker import RegionPicker  # noqa: E402
from src.report import FOLDER as REPORT_FOLDER, save_report  # noqa: E402
from src.setup_check import ensure_ready, start_ollama  # noqa: E402
from src.text_filter import lines_to_translate  # noqa: E402
from src.uninstall import UninstallDialog, remove  # noqa: E402
from src.watcher import Watcher  # noqa: E402
from src.intro import Intro  # noqa: E402
from src.welcome import Welcome  # noqa: E402

VK_ESCAPE, VK_F6, VK_F7, VK_F8, VK_F9, VK_F10 = 0x1B, 0x75, 0x76, 0x77, 0x78, 0x79
TRANSLATE, REPORT, PICK, TOGGLE = 1, 2, 3, 4  # 단축키 번호
WM_HOTKEY = 0x0312
user32 = ctypes.windll.user32


class Events(QObject):
    hotkey = Signal(int)  # 눌린 단축키 번호 (TRANSLATE 또는 REPORT)
    started = Signal(tuple)          # 게임 창 좌표
    translated = Signal(tuple, float, str, tuple, tuple, bool)  # (원문 상자, 한 줄 높이, 한국어, 배경색, 글자색, 가운데 정렬)
    status = Signal(str)
    pre_progress = Signal(int, int)  # 모드팩 미리 번역: (끝낸 수, 전체 수)
    pre_done = Signal(str)


def listen_hotkey(events):
    """F6, F7, F9, F10을 전역 단축키로 등록한다. 게임이 맨 앞에 있어도 눌림을 받는다.
    Esc는 게임도 써야 하므로 등록하지 않고, 번역 중일 때만 눌렸는지 살핀다 (on_peek)."""
    for key_id, vk, name in ((TRANSLATE, VK_F9, "F9"), (REPORT, VK_F10, "F10"), (PICK, VK_F7, "F7"), (TOGGLE, VK_F6, "F6")):
        if not user32.RegisterHotKey(None, key_id, 0, vk):
            print(f"{name} 단축키를 등록하지 못했어요. 다른 프로그램이 쓰고 있을 수 있어요.")
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
        if msg.message == WM_HOTKEY:
            events.hotkey.emit(msg.wParam)


RECENT = deque(maxlen=3)  # 바로 앞 화면들에서 번역한 "영어 → 한국어" (대화가 화면마다 한 줄씩 나올 때 말투를 잇는다)


def _context(paragraph, paragraphs, limit=400):
    """FR-5: 이 문단의 번역에 참고할 앞 문장 — 앞 화면의 번역 결과 + 같은 화면의 바로 앞 문단 2개."""
    i = paragraphs.index(paragraph)
    near = [p["text"] for p in paragraphs[max(0, i - 2):i]]
    result, size = [], 0
    for text in list(RECENT) + near:
        if text != paragraph["text"] and size + len(text) <= limit:
            result.append(text)
            size += len(text)
    return tuple(result)


def run_pipeline(events, profile, region=None, cancel=None):
    """번역하고, 문제 저장(F10)에 쓸 기록을 돌려준다. cancel이 켜지면(Esc) 남은 번역을 그만둔다."""
    image, rect = capture_foreground(region)
    results = []
    events.started.emit(rect)
    events.status.emit("글자 읽는 중…")
    lines = lines_to_translate(read_lines(image))
    if region is None:  # 창 제목 줄, 브라우저면 탭·주소창 글자는 뺀다 (FR-18)
        top = top_margin()
        lines = [x for x in lines if x["box"][1] >= top]
    paragraphs = group_paragraphs(lines, image)
    pixels = as_array(image)
    # 문단 4개를 동시에 번역 요청한다. 그래픽카드가 한꺼번에 처리해서 한 개씩보다 약 3배 빠르다.
    with ThreadPoolExecutor(4) as pool:
        jobs = {pool.submit(translate_cached, p["text"], profile, _context(p, paragraphs)): p for p in paragraphs}
        for i, job in enumerate(as_completed(jobs), 1):
            if cancel is not None and cancel.is_set():
                pool.shutdown(wait=False, cancel_futures=True)
                break
            p = jobs[job]
            results.append((p, job.result()))
            if job.result():  # 번역이 실패(빈 문자열)하면 원문을 가리지 않고 그대로 둔다
                events.translated.emit(p["box"], p["line_height"], job.result(), *box_colors(pixels, p["box"]),
                                       p["centered"])
            events.status.emit(f"번역 중… {i}/{len(paragraphs)}" if i < len(paragraphs) else "")
    events.status.emit("")
    RECENT.extend(f"{p['text']} → {ko}" for p, ko in results[-2:] if ko and len(p["text"].split()) >= 3)
    return {"image": image, "rect": rect, "profile": profile["game"], "results": results}


def tray_icon(on=True):
    return icons.tray(on)


class TranslatorApp:
    def __init__(self, app):
        self.app = app
        self.settings = config.load()
        translator.MODEL = config.model_name(self.settings)
        self.profiles = {p.stem: translator.load_profile(p.stem) for p in sorted(translator.PROFILES.glob("*.json"))}
        self.overlay, self.events = Overlay(), Events()
        self.busy = threading.Event()
        self.cancel = threading.Event()  # Esc로 번역 중단
        self.picker = RegionPicker()
        self.picker.picked.connect(self.set_region)
        self.last = {}  # 마지막 번역 기록 (문제 저장용)
        self.watcher = Watcher()
        self.peeking = False
        self.pre_stop = None  # 모드팩 미리 번역 중이면 멈춤 스위치(threading.Event)

        self.events.hotkey.connect(self.on_hotkey)
        self.events.started.connect(self.on_started)
        self.events.translated.connect(self.overlay.add)
        self.events.status.connect(self.overlay.set_status)
        self.events.pre_progress.connect(self.on_pre_progress)
        self.events.pre_done.connect(self.on_pre_done)
        threading.Thread(target=listen_hotkey, args=(self.events,), daemon=True).start()

        self.watch_timer = QTimer()  # 자동 번역: 0.4초마다 화면 변화 확인
        self.watch_timer.timeout.connect(self.on_watch)
        self.peek_timer = QTimer()   # F8을 누르고 있는지 0.05초마다 확인
        self.peek_timer.timeout.connect(self.on_peek)
        self.peek_timer.start(50)
        self.steam_timer = QTimer()  # 시작 방식 "Steam 켤 때 같이"
        self.steam_timer.timeout.connect(self.check_steam)
        self.build_tray()
        if startup.can_register():  # 새 버전을 다른 폴더에 풀어도 시작 프로그램이 새 exe를 가리키게
            startup.apply(self.settings["start_mode"])
        self.start_steam_watch()
        self.set_auto(self.settings["auto"])
        self.tray.setIcon(tray_icon(self.settings["enabled"]))
        if not self.settings["welcomed"]:  # 처음 실행이면 비둘기 그림 → 사용법 안내 (FR-17)
            intro = Intro()
            intro.exec()
            if not intro.skipped:  # "건너뛰기"를 누르면 안내 창 없이 바로 시작
                Welcome().exec()
            self.settings["welcomed"] = True
            config.save(self.settings)

    # ---------- 작업 표시줄 아이콘 메뉴 ----------
    def build_tray(self):
        self.tray = QSystemTrayIcon(tray_icon())
        self.tray.setToolTip("뭐라노? (F6 켜기/끄기, F9 번역, F8 원문 보기)")
        menu = QMenu()
        self.enable_action = QAction("번역 켜기 (F6)", menu, checkable=True, checked=self.settings["enabled"])
        self.enable_action.triggered.connect(self.set_enabled)
        menu.addAction(self.enable_action)
        menu.addSeparator()
        games = menu.addMenu("게임 고르기")
        group = QActionGroup(menu)
        choices = [("auto", "자동 (앞에 있는 창을 보고 고르기)")] + [(n, p["game"]) for n, p in self.profiles.items()]
        for name, label in choices:
            act = QAction(label, games, checkable=True, checked=(name == self.settings["profile"]))
            act.triggered.connect(lambda _=False, n=name: self.set_profile(n))
            group.addAction(act)
            games.addAction(act)
        self.auto_action = QAction("화면이 바뀌면 자동 번역", menu, checkable=True)
        self.auto_action.triggered.connect(self.set_auto)
        menu.addAction(self.auto_action)
        menu.addAction("번역할 영역 고르기 (F7)", self.toggle_region)
        self.clear_region_action = menu.addAction("영역 지우기 (창 전체 번역)", lambda: self.set_region(None))
        self.clear_region_action.setEnabled(bool(self.settings["region"]))
        sizes = menu.addMenu("번역 모델 크기")
        size_group = QActionGroup(menu)
        recommended = config.recommended_tier()
        for tier, label in (("small", "작게 (빠름, 메모리 적게)"), ("medium", "보통"),
                            ("large", "크게 (품질 최고, 메모리 많이)")):
            text = label + (" ← 이 PC 추천" if tier == recommended else "")
            act = QAction(text, sizes, checkable=True, checked=(tier == self.settings["tier"]))
            act.triggered.connect(lambda _=False, t=tier: self.set_tier(t))
            size_group.addAction(act)
            sizes.addAction(act)
        starts = menu.addMenu("시작 방식")
        start_group = QActionGroup(menu)
        for mode, label in startup.MODES.items():
            act = QAction(label, starts, checkable=True, checked=(mode == self.settings["start_mode"]))
            act.triggered.connect(lambda _=False, m=mode: self.set_start_mode(m))
            start_group.addAction(act)
            starts.addAction(act)
        starts.setEnabled(startup.can_register())  # 개발용 python 실행에서는 등록하지 않는다
        menu.addSeparator()
        self.pre_action = menu.addAction("모드팩 미리 번역하기…", self.toggle_pretranslate)
        menu.addAction("문제 저장 폴더 열기", self.open_reports)
        menu.addAction("사용법 보기", lambda: Welcome().exec())
        menu.addAction("완전히 지우기…", self.uninstall)
        menu.addAction("끄기", self.app.quit)
        self.tray.setContextMenu(menu)
        # 아이콘을 왼쪽 클릭하면 번역 켜기/끄기 (오른쪽 클릭은 메뉴)
        self.tray.activated.connect(
            lambda reason: reason == QSystemTrayIcon.Trigger and self.set_enabled(not self.settings["enabled"]))
        self.tray.show()
        self.tray.showMessage("뭐라노?", "준비 완료! 게임에서 F9를 누르면 번역해요.", QSystemTrayIcon.Information, 4000)

    def set_profile(self, name):
        self.settings["profile"] = name
        config.save(self.settings)

    def active_profile(self):
        """지금 번역에 쓸 게임 프로필. "자동"이면 앞에 있는 창 제목(windows)이나 프로그램 이름(programs)을 본다.
        모드팩은 창 제목이 모드팩 이름(예: "Homestead")이라, 마인크래프트는 프로그램 이름(javaw.exe)으로 알아본다."""
        if self.settings["profile"] != "auto":
            return self.profiles[self.settings["profile"]]
        title, exe = foreground_title().lower(), foreground_exe()
        for profile in self.profiles.values():
            if any(word.lower() in title for word in profile.get("windows", [])) or exe in profile.get("programs", []):
                return profile
        return self.profiles["general"]

    def set_start_mode(self, mode):
        self.settings["start_mode"] = mode
        config.save(self.settings)
        startup.apply(mode)
        self.start_steam_watch()
        self.tray.showMessage("뭐라노?", f"시작 방식: {startup.MODES[mode]}")

    def start_steam_watch(self):
        """Steam 켤 때 같이: 5초마다 Steam이 켜져 있는지 보고, 켜지면 번역 켜기 / 꺼지면 끄기."""
        self.steam_seen = None
        if self.settings["start_mode"] == "steam":
            self.steam_timer.start(5000)
            self.check_steam()
        else:
            self.steam_timer.stop()

    def check_steam(self):
        running = startup.is_running("steam.exe")
        if running != self.steam_seen:
            self.steam_seen = running
            if running != self.settings["enabled"]:
                self.set_enabled(running)

    def set_enabled(self, on):
        """번역 켜기/끄기 (FR-16). 끄면 자동 번역도 멈추고, 단축키도 무시하고, 떠 있는 번역도 지운다."""
        self.settings["enabled"] = bool(on)
        config.save(self.settings)
        self.enable_action.setChecked(bool(on))
        self.tray.setIcon(tray_icon(on))
        if not on:
            self.cancel.set()
            self.overlay.hide()
        self.set_auto(self.settings["auto"])
        self.tray.showMessage("뭐라노?", "번역을 켰어요" if on else "번역을 껐어요. F6이나 아이콘을 누르면 다시 켜져요")

    def set_auto(self, on):
        self.settings["auto"] = bool(on)
        config.save(self.settings)
        self.auto_action.setChecked(bool(on))
        if on and self.settings["enabled"]:
            self.watch_timer.start(400)
        else:
            self.watch_timer.stop()

    def set_region(self, region):
        self.settings["region"] = list(region) if region else None
        config.save(self.settings)
        self.clear_region_action.setEnabled(bool(region))
        self.overlay.hide()
        self.watcher = Watcher()  # 보는 곳이 바뀌었으니 화면 기억을 새로 시작한다
        if region:
            self.tray.showMessage("뭐라노?", "이제 고른 영역 안만 번역해요. 영역 지우기는 비둘기 아이콘 메뉴에서.")
            self.watcher.mark_translated(self.region())
            self.translate_now()

    def toggle_region(self):
        """F7: 영역이 없으면 고르고, 이미 있으면 풀어서 화면 전체를 번역한다."""
        if self.settings["region"]:
            self.set_region(None)
            self.tray.showMessage("뭐라노?", "영역을 풀었어요. 이제 화면 전체를 번역해요.")
        else:
            self.overlay.hide()
            self.picker.open()

    def region(self):
        return tuple(self.settings["region"]) if self.settings["region"] else None

    def set_tier(self, tier):
        model = config.MODELS[tier]
        if ensure_ready(model):  # 처음 고른 크기면 모델을 내려받는다
            self.settings["tier"] = tier
            config.save(self.settings)
            translator.MODEL = model

    # ---------- 모드팩 미리 번역 (FR-15) ----------
    def toggle_pretranslate(self):
        if self.pre_stop is not None:  # 진행 중이면 멈춘다 (다음에 이어서 할 수 있다)
            self.pre_stop.set()
            return
        folder = QFileDialog.getExistingDirectory(None, "모드팩 폴더 고르기 (안에 mods 폴더가 있는 곳)",
                                                  str(default_folder()))
        if not folder:
            return
        folder = Path(folder)
        if not (folder / "mods").is_dir():
            QMessageBox.warning(None, "뭐라노?", "이 폴더에는 mods 폴더가 없어요.\n모드팩 폴더(안에 mods가 있는 곳)를 골라 주세요.")
            return
        self.pre_stop = threading.Event()
        profile = translator.load_profile("minecraft")
        self.tray.showMessage("뭐라노?", "모드팩 미리 번역을 시작했어요. 메뉴에서 진행 상황을 볼 수 있어요.")

        def work():
            try:
                done, total = pretranslate(folder, profile, self.events.pre_progress.emit, self.pre_stop)
                stopped = self.pre_stop.is_set()
                self.events.pre_done.emit("미리 번역을 멈췄어요. 다음에 누르면 이어서 해요." if stopped
                                          else f"모드팩 미리 번역 끝! 문장 {total:,}개 준비 완료")
            except urllib.error.URLError:
                self.events.pre_done.emit("번역 엔진(Ollama)이 꺼져 있어서 멈췄어요. 다시 누르면 이어서 해요.")
        threading.Thread(target=work, daemon=True).start()

    def on_pre_progress(self, done, total):
        self.pre_action.setText(f"미리 번역 중 {done:,}/{total:,} (누르면 멈추기)")
        self.tray.setToolTip(f"뭐라노? - 모드팩 미리 번역 {done:,}/{total:,}")

    def on_pre_done(self, message):
        self.pre_stop = None
        self.pre_action.setText("모드팩 미리 번역하기…")
        self.tray.setToolTip("뭐라노? (F6 켜기/끄기, F9 번역, F8 원문 보기)")
        self.tray.showMessage("뭐라노?", message)

    def uninstall(self):
        """완전히 지우기: 지울 것을 고르게 한 뒤 지우고 프로그램을 끝낸다."""
        dialog = UninstallDialog()
        if dialog.exec() != UninstallDialog.Accepted:
            return
        self.watch_timer.stop()
        self.steam_timer.stop()
        if self.pre_stop is not None:
            self.pre_stop.set()
        done = remove(dialog.choices())
        QMessageBox.information(None, "뭐라노?", "지웠어요.\n\n" + "\n".join("• " + d for d in done))
        self.tray.hide()
        self.app.quit()

    def open_reports(self):
        REPORT_FOLDER.mkdir(parents=True, exist_ok=True)
        os.startfile(REPORT_FOLDER)

    # ---------- 번역 ----------
    def translate_now(self):
        if self.busy.is_set():
            return
        self.busy.set()
        self.cancel.clear()

        def work():
            retry = False
            try:
                self.last.update(run_pipeline(self.events, self.active_profile(), self.region(), self.cancel))
            except urllib.error.URLError:  # 번역 엔진(Ollama)이 꺼져 있다 → 다시 켜고 한 번 더 번역한다
                self.events.status.emit("번역 엔진을 다시 켜는 중…")
                retry = start_ollama()
                self.events.status.emit("" if retry else "번역 엔진(Ollama)을 켜지 못했어요")
            finally:
                self.busy.clear()
            if retry:
                self.translate_now()
        threading.Thread(target=work, daemon=True).start()

    def on_started(self, rect):
        if not self.cancel.is_set():  # Esc로 이미 멈췄으면 번역 창을 다시 띄우지 않는다
            self.overlay.show_over(rect)

    def on_hotkey(self, key_id):
        if key_id == TOGGLE:  # F6: 게임 중에 바로 번역 켜기/끄기 (꺼져 있어도 동작해야 한다)
            self.set_enabled(not self.settings["enabled"])
            return
        if not self.settings["enabled"]:  # 번역이 꺼져 있으면 다른 단축키는 쉰다
            return
        if key_id == REPORT:
            self.on_report()
        elif key_id == PICK:
            self.toggle_region()
        elif self.overlay.isVisible() and not self.busy.is_set():  # 번역이 떠 있으면 지운다
            self.overlay.hide()
        else:
            self.watcher.mark_translated(self.region())
            self.translate_now()

    def on_watch(self):
        if self.busy.is_set() or self.peeking:
            return
        state = self.watcher.tick(self.region())
        if state == "changed":  # 화면이 바뀌기 시작하면 예전 번역은 자리가 안 맞으니 지운다
            self.overlay.hide()
        elif state == "settled":
            self.translate_now()

    def on_peek(self):
        """F8을 누르고 있는 동안만 번역을 숨긴다. Esc를 누르면 번역을 멈추고 지운다."""
        if user32.GetAsyncKeyState(VK_ESCAPE) & 0x8000 and (self.busy.is_set() or self.overlay.isVisible()):
            self.cancel.set()
            self.overlay.hide()
        held = bool(user32.GetAsyncKeyState(VK_F8) & 0x8000)
        if held and not self.peeking and self.overlay.isVisible():
            self.peeking = True
            self.overlay.setWindowOpacity(0.0)
        elif not held and self.peeking:
            self.peeking = False
            self.overlay.setWindowOpacity(1.0)

    def on_report(self):
        if not self.last or not self.overlay.isVisible():  # 번역이 떠 있을 때만 저장한다
            self.tray.showMessage("뭐라노?", "먼저 F9로 번역한 다음, 번역이 떠 있을 때 F10을 누르세요.")
            return
        # 번역이 덮인 화면도 찍히도록 잠깐 허용한다. 화면에 반영되려면 잠깐 기다려야 해서 0.3초 뒤에 찍는다.
        self.overlay.set_capturable(True)

        def save():
            try:
                folder = save_report(self.last)
            finally:
                self.overlay.set_capturable(False)
            print("문제 저장:", folder)
            self.overlay.set_status("문제 저장 완료! (문서 폴더)")
            QTimer.singleShot(3000, lambda: self.overlay.set_status(""))
        QTimer.singleShot(300, save)


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # 창이 없어도 작업 표시줄 아이콘으로 계속 돈다
    if not ensure_ready(config.model_name(config.load())):
        return
    TranslatorApp(app)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

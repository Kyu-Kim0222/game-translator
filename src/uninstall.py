"""완전히 지우기: 번역기가 PC에 남긴 것을 골라서 지운다. (작업 표시줄 메뉴 "완전히 지우기…")

지울 수 있는 것
- 번역기 설정·저장된 번역    %LOCALAPPDATA%\\game-translator
- 시작 프로그램 등록          (항상 해제)
- 번역 모델                  이 프로그램이 쓰는 EXAONE 3.5 모델만 (Ollama의 다른 모델은 건드리지 않는다)
- 문제 저장 폴더              문서\\게임번역기_문제저장 (기본은 남겨 둠: 사용자가 저장한 것)
- Ollama 프로그램             Ollama 자체 제거 프로그램 실행 (기본은 남겨 둠: 다른 프로그램이 쓸 수 있음)
- 이 프로그램 폴더            exe가 끝난 뒤 지운다 (설치 파일로 실행했을 때만)
"""
import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from src import settings as config
from src import startup
from src.report import FOLDER as REPORT_FOLDER
from src.setup_check import OLLAMA, OLLAMA_EXE

HIDDEN = subprocess.CREATE_NO_WINDOW


def program_folder():
    """설치 파일(exe)로 실행 중이면 그 폴더. 개발용 python 실행이면 None (소스 폴더를 지우면 안 된다)."""
    if not startup.can_register():
        return None
    folder = Path(sys.executable).parent
    return folder if (folder / "_internal").is_dir() else None


def delete_models():
    """이 프로그램이 받은 번역 모델만 Ollama에서 지운다. 지운 모델 이름 목록을 돌려준다."""
    removed = []
    for model in config.MODELS.values():
        req = urllib.request.Request(OLLAMA + "/api/delete", json.dumps({"model": model}).encode(),
                                     {"Content-Type": "application/json"}, method="DELETE")
        try:
            urllib.request.urlopen(req, timeout=30)
            removed.append(model)
        except urllib.error.HTTPError:  # 받은 적 없는 모델이면 404 → 건너뛴다
            pass
    return removed


def remove(choices):
    """choices: {"data", "models", "reports", "ollama", "program"} 중 지울 것. 돌려주는 값: 한 일 목록."""
    done = []
    startup.apply("manual")
    done.append("시작 프로그램 등록 해제")
    if "models" in choices:
        try:
            done += [f"번역 모델 삭제: {m}" for m in delete_models()]
        except urllib.error.URLError:
            done.append("번역 모델: Ollama가 꺼져 있어서 지우지 못했어요")
    if "reports" in choices and REPORT_FOLDER.exists():
        shutil.rmtree(REPORT_FOLDER, ignore_errors=True)
        done.append("문제 저장 폴더 삭제")
    if "data" in choices and config.FILE.parent.exists():
        shutil.rmtree(config.FILE.parent, ignore_errors=True)
        done.append("설정·저장된 번역 삭제")
    if "ollama" in choices:
        uninstaller = OLLAMA_EXE.parent / "unins000.exe"
        if uninstaller.exists():
            subprocess.Popen([str(uninstaller)])  # Ollama 자체 제거 창이 뜬다
            done.append("Ollama 제거 프로그램 실행")
    if "program" in choices and program_folder():
        # 실행 중인 exe는 자기 폴더를 못 지우므로, 이 프로그램이 끝나고 3초 뒤에 지우게 한다
        subprocess.Popen(f'cmd /c timeout /t 3 /nobreak >nul & rmdir /s /q "{program_folder()}"',
                         creationflags=HIDDEN, shell=True)
        done.append("프로그램 폴더 삭제 예약")
    return done


class UninstallDialog(QDialog):
    def __init__(self):
        super().__init__(None, Qt.WindowStaysOnTopHint)
        self.setWindowTitle("게임 번역기 완전히 지우기")
        self.setMinimumWidth(460)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("<b>무엇을 지울까요?</b> 지운 것은 되돌릴 수 없어요."))
        self.boxes = {}
        options = [
            ("data", "번역기 설정과 저장된 번역", True),
            ("models", "번역 모델 (약 2~20GB, 이 프로그램이 받은 것만)", True),
            ("program", "이 프로그램 폴더 (게임 번역기.exe가 있는 폴더)", program_folder() is not None),
            ("reports", "문제 저장 폴더 (문서\\게임번역기_문제저장)", False),
            ("ollama", "Ollama 프로그램 (다른 프로그램이 쓰고 있으면 남겨 두세요)", False),
        ]
        for key, label, checked in options:
            box = QCheckBox(label)
            box.setChecked(checked)
            if key == "program" and program_folder() is None:
                box.setEnabled(False)
            self.boxes[key] = box
            layout.addWidget(box)
        layout.addWidget(QLabel("시작 프로그램 등록은 항상 해제해요. 지운 뒤 번역기는 꺼져요."))
        buttons = QHBoxLayout()
        cancel, ok = QPushButton("취소"), QPushButton("지우기")
        cancel.clicked.connect(self.reject)
        ok.clicked.connect(self.accept)
        buttons.addStretch(1)
        buttons.addWidget(cancel)
        buttons.addWidget(ok)
        layout.addLayout(buttons)

    def choices(self):
        return {key for key, box in self.boxes.items() if box.isChecked() and box.isEnabled()}

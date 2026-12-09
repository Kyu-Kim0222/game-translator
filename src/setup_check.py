"""첫 실행 준비 (NFR-7): 번역 엔진(Ollama)과 번역 모델이 없으면 친구 대신 설치·다운로드한다.

- Ollama가 꺼져 있으면 켠다.
- Ollama가 없으면 "설치할까요?"라고 묻고, 예를 누르면 공식 설치 스크립트로 설치한다.
- 번역 모델이 없으면 진행 막대를 보여 주며 내려받는다 (처음 한 번, 수 GB).
"""
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox, QProgressDialog

OLLAMA = "http://127.0.0.1:11434"
OLLAMA_EXE = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Ollama" / "ollama.exe"
HIDDEN = subprocess.CREATE_NO_WINDOW


def _running():
    try:
        urllib.request.urlopen(OLLAMA + "/api/tags", timeout=2)
        return True
    except (urllib.error.URLError, OSError):
        return False


def _wait_running(seconds):
    for _ in range(seconds):
        if _running():
            return True
        time.sleep(1)
    return False


def _install_ollama():
    # Ollama 공식 설치 명령 (https://ollama.com/download/windows). 설치 파일의 서명을 스스로 확인한다.
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                    "irm https://ollama.com/install.ps1 | iex"], creationflags=HIDDEN, check=False)


def start_ollama():
    """꺼져 있는 Ollama를 화면 없이 켠다. 켜지면 True. (게임 중 Ollama가 꺼졌을 때도 쓴다)"""
    if _running():
        return True
    if OLLAMA_EXE.exists():
        subprocess.Popen([str(OLLAMA_EXE), "serve"], creationflags=HIDDEN)
    return _wait_running(30)


def _has_model(model):
    tags = json.loads(urllib.request.urlopen(OLLAMA + "/api/tags", timeout=5).read())
    return any(m["name"] == model for m in tags["models"])


def _pull_model(model):
    """모델을 내려받는다. 연결이 끊겨도(예: 방금 설치한 Ollama가 다시 켜질 때) 이어받기로 몇 번 다시 시도한다."""
    dialog = QProgressDialog(f"번역 모델을 내려받는 중이에요 ({model}).\n처음 한 번만 필요해요.", "취소", 0, 100)
    dialog.setWindowTitle("뭐라노? 준비")
    dialog.setMinimumDuration(0)
    for attempt in range(5):
        try:
            if _pull_once(model, dialog):
                dialog.close()
                return True
            return False  # 친구가 취소
        except (OSError, ValueError, urllib.error.URLError):
            dialog.setLabelText(f"연결이 끊겨서 이어서 받는 중이에요… ({attempt + 1}/5)\n({model})")
            QApplication.processEvents()
            time.sleep(3)
            start_ollama()
    dialog.close()
    QMessageBox.warning(None, "뭐라노? 준비",
                        "번역 모델을 내려받지 못했어요. 인터넷 연결을 확인하고 다시 실행해 주세요.\n"
                        "(받던 데까지는 저장돼 있어서 다시 실행하면 이어서 받아요)")
    return False


def _pull_once(model, dialog):
    """한 번 받아 본다. 다 받으면 True, 취소하면 False, 연결이 끊기면 예외."""
    req = urllib.request.Request(OLLAMA + "/api/pull", json.dumps({"model": model}).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        for raw in resp:
            line = json.loads(raw)
            if line.get("error"):
                raise OSError(line["error"])
            if line.get("total"):
                dialog.setValue(int(line.get("completed", 0) * 100 / line["total"]))
            QApplication.processEvents()
            if dialog.wasCanceled():
                return False
            if line.get("status") == "success":
                return True
    raise OSError("다운로드가 끝나기 전에 연결이 닫힘")


def ensure_ready(model):
    """번역할 준비가 됐으면 True. 친구가 설치를 거절하면 False."""
    if not _running():
        if not OLLAMA_EXE.exists():
            answer = QMessageBox.question(
                None, "뭐라노? 준비",
                "번역에 쓰는 무료 프로그램(Ollama)이 없어요.\n지금 설치할까요? (약 1GB, 몇 분 걸려요)")
            if answer != QMessageBox.Yes:
                return False
            box = QMessageBox(QMessageBox.Information, "뭐라노? 준비", "Ollama를 설치하는 중이에요. 잠시만 기다려 주세요…")
            box.setStandardButtons(QMessageBox.NoButton)
            box.show()
            QApplication.processEvents()
            _install_ollama()
            box.close()
        if not start_ollama():
            QMessageBox.warning(None, "뭐라노? 준비", "Ollama를 켜지 못했어요. 컴퓨터를 다시 켠 뒤 다시 실행해 주세요.")
            return False
    try:
        has = _has_model(model)
    except (OSError, ValueError):
        has = False
    if not has:
        return _pull_model(model)
    return True

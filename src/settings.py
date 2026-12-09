"""사용자 설정 (T2.6, FR-1, FR-11). 저장 위치: %LOCALAPPDATA%\\game-translator\\settings.json

설정 파일을 메모장으로 열어 한 줄만 바꿔도 되고, 작업 표시줄 아이콘 메뉴에서 바꿔도 된다.
"""
import json
import os
import subprocess
from pathlib import Path

FILE = Path(os.environ["LOCALAPPDATA"]) / "game-translator" / "settings.json"

# 모델 단계 (NFR-6). 같은 회사(LG EXAONE 3.5) 모델의 크기만 다르다 → 말투·용어 처리가 비슷하다.
MODELS = {
    "small": "exaone3.5:2.4b",   # 약 1.6GB. 그래픽 메모리가 적거나 게임이 무거울 때
    "medium": "exaone3.5:7.8b",  # 약 5GB. 기본 (docs/decisions/0003)
    "large": "exaone3.5:32b",    # 약 20GB. 그래픽 메모리 24GB 이상
}


def vram_gb():
    """NVIDIA 그래픽카드 메모리(GB). 알 수 없으면 0."""
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
        return int(out.stdout.split()[0]) / 1024
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return 0


def recommended_tier():
    """게임과 같이 써도 남는 그래픽 메모리를 기준으로 가장 좋은 단계를 고른다."""
    gb = vram_gb()
    if gb >= 24:
        return "large"
    if gb >= 7.5:  # "8GB" 카드는 실제로 7.9GB 정도로 보고된다
        return "medium"
    return "small"


DEFAULTS = {
    "profile": "auto",     # profiles/ 안의 게임 프로필 이름. "auto"면 앞에 있는 창 제목을 보고 고른다
    "start_mode": "manual",  # 켜는 방식 (FR-11): manual / boot / steam
    "auto": True,          # 화면이 바뀌면 자동 번역 (FR-1, 사용자 확정: 기본으로 켬)
    "region": None,        # 번역할 영역 [왼쪽, 위, 오른쪽, 아래]. 없으면 맨 앞 창 전체 (FR-9)
    "enabled": True,       # 번역 켜기/끄기 (FR-16)
    "welcomed": False,     # 처음 실행 안내를 봤는지 (FR-17)
}


def load():
    data = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}
    settings = {**DEFAULTS, **data}
    if "tier" not in settings:  # 첫 실행: 그래픽카드를 보고 추천 단계를 정한다
        settings["tier"] = recommended_tier()
        save(settings)
    return settings


def save(settings):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")


def model_name(settings):
    return MODELS[settings["tier"]]

"""T1.1: 지금 맨 앞에 있는 창(게임 창)을 캡처한다.

화면에 보이는 픽셀만 복사한다. 게임 프로세스에는 손대지 않는다 (CLAUDE.md 제약).
테두리 없는 창 모드(Borderless Windowed)를 전제로 한다 (spec NFR-4).
"""
import ctypes
from ctypes import wintypes

import mss
from PIL import Image

user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi
DWMWA_EXTENDED_FRAME_BOUNDS = 9

# 화면 배율(125%, 150% 등)에서도 실제 픽셀 좌표를 받도록 설정한다
user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # PER_MONITOR_AWARE_V2


def foreground_window_rect():
    """맨 앞 창의 (왼쪽, 위, 오른쪽, 아래) 화면 좌표. 창 그림자는 뺀다."""
    hwnd = user32.GetForegroundWindow()
    rect = wintypes.RECT()
    dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(rect), ctypes.sizeof(rect))
    return rect.left, rect.top, rect.right, rect.bottom


def capture_foreground(region=None):
    """맨 앞 창(또는 사용자가 정한 영역 region)을 캡처해 (이미지, 화면 좌표)를 돌려준다."""
    l, t, r, b = region or foreground_window_rect()
    with mss.MSS() as sct:
        shot = sct.grab({"left": l, "top": t, "width": r - l, "height": b - t})
    return Image.frombytes("RGB", shot.size, shot.rgb), (l, t, r, b)


if __name__ == "__main__":
    # 실행하고 3초 안에 게임 창을 클릭하면, 그 창을 capture.png로 저장한다
    import time
    print("3초 안에 캡처할 창을 클릭하세요...")
    time.sleep(3)
    img, rect = capture_foreground()
    img.save("capture.png")
    print("저장: capture.png", rect, img.size)

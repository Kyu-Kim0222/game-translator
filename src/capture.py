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


def foreground_title():
    """맨 앞 창의 제목 (게임 자동 인식에 쓴다. 예: "Minecraft* 1.20.1")."""
    hwnd = user32.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, buf, 512)
    return buf.value


BROWSERS = {"chrome.exe", "whale.exe", "firefox.exe", "msedge.exe", "opera.exe", "brave.exe"}
BROWSER_TOP = 120  # 100% 화면 배율에서 탭 줄 + 주소창 + 북마크 줄 높이(픽셀). 배율에 맞춰 늘린다


def foreground_exe():
    """맨 앞 창 주인 프로그램 이름 (예: "javaw.exe"). 이름만 보는 가벼운 확인이라 게임에 손대지 않는다."""
    hwnd = user32.GetForegroundWindow()
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid.value)  # 이름만 읽는 권한
    if not handle:
        return ""
    try:
        buf, size = ctypes.create_unicode_buffer(512), wintypes.DWORD(512)
        ctypes.windll.kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size))
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)
    return buf.value.rsplit("\\", 1)[-1].lower()


def top_margin():
    """캡처한 창 그림에서 번역하지 않을 위쪽 높이(픽셀).
    - 창 제목 줄: 게임 내용이 아니다 (예: 모드팩 이름 "Homestead"가 번역되어 덮이던 문제)
    - 인터넷 브라우저면 탭 줄·주소창·북마크 줄도 뺀다 (FR-18)"""
    hwnd = user32.GetForegroundWindow()
    origin = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(origin))  # 제목 줄 아래, 실제 게임 화면이 시작하는 곳
    title_bar = max(0, origin.y - foreground_window_rect()[1])
    if foreground_exe() not in BROWSERS:
        return title_bar
    return title_bar + int(BROWSER_TOP * user32.GetDpiForWindow(hwnd) / 96)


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

"""T1.0 (FR-1): 게임 화면이 바뀐 뒤 멈춘 순간을 알아챈다.

0.4초마다 게임 창을 아주 작게(흑백, 1/8 크기) 찍어 이전 장면과 비교한다.
- 많이 달라지면 "바뀌는 중"
- 바뀐 뒤 두 번 연속 거의 같으면 "멈췄다" → 한 번만 신호를 보낸다
- 마지막으로 번역한 화면과 같으면 신호를 보내지 않는다 (같은 화면을 또 번역하지 않게)
번역 창은 캡처에서 빠지도록 설정되어 있어서(overlay.py), 번역이 뜬 것 때문에 "바뀌었다"고 착각하지 않는다.
"""
import mss
from PIL import Image, ImageChops, ImageStat

from src.capture import foreground_window_rect

CHANGED = 6.0  # 픽셀 밝기 차이 평균(0~255)이 이보다 크면 화면이 바뀐 것
STILL = 1.5    # 이보다 작으면 멈춘 것


def _thumb(rect):
    l, t, r, b = rect
    with mss.MSS() as sct:
        shot = sct.grab({"left": l, "top": t, "width": max(r - l, 8), "height": max(b - t, 8)})
    img = Image.frombytes("RGB", shot.size, shot.rgb).convert("L")
    return img.resize((max(img.width // 8, 1), max(img.height // 8, 1)))


def _diff(a, b):
    if a is None or b is None or a.size != b.size:
        return 255.0
    return ImageStat.Stat(ImageChops.difference(a, b)).mean[0]


class Watcher:
    """tick()을 0.4초마다 부른다. region을 주면 그 영역만 본다. "changed"(바뀌기 시작) / "settled"(멈춤, 번역할 때) / None 을 돌려준다."""

    def __init__(self):
        self.prev = None
        self.moving = False
        self.still_count = 0
        self.last_translated = None

    def tick(self, region=None):
        thumb = _thumb(region or foreground_window_rect())
        d = _diff(thumb, self.prev)
        self.prev = thumb
        if d > CHANGED:
            self.still_count = 0
            if not self.moving:
                self.moving = True
                return "changed"
            return None
        if self.moving and d < STILL:
            self.still_count += 1
            if self.still_count >= 2:
                self.moving = False
                if _diff(thumb, self.last_translated) > CHANGED:  # 이미 번역한 화면이면 건너뛴다
                    self.last_translated = thumb
                    return "settled"
        return None

    def mark_translated(self, region=None):
        """수동(F9) 번역을 했을 때, 지금 화면을 '번역한 화면'으로 기억한다."""
        self.last_translated = _thumb(region or foreground_window_rect())

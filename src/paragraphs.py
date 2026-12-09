"""T1.3b: 화면에서 줄이 바뀌어 잘린 문장을 한 문단으로 다시 묶는다.

OCR은 화면에 보이는 줄마다 따로 돌려준다. 그대로 번역하면 문장이 잘려 뜻이 이상해진다.
아래 조건을 모두 만족하면 "같은 문단의 다음 줄"로 본다.
  1. 바로 위 줄과 세로 간격이 좁다 (줄 높이의 절반 미만)
  2. 왼쪽 끝이 맞거나(왼쪽 정렬), 가운데가 맞는다(가운데 정렬)
  3. 위 줄이 3단어 이상이거나, 아래 줄이 소문자로 시작한다 (문장이 이어진다는 뜻).
     짧은 제목·메뉴 항목 아래에 다른 글이 붙는 것을 막는다
  4. 목록 기호(-, •, *)로 시작하지 않고, "이름: 값" 모양(툴팁 항목)도 아니다
  5. (화면 이미지를 주면) 글자색이 비슷하다. 흰 제목 아래 회색 항목 목록은 다른 문단이다
  6. 위아래 줄이 둘 다 "제목 모양"(짧고, 주요 단어가 모두 대문자로 시작)이면 묶지 않는다.
     퀘스트 챕터 목록처럼 제목이 줄마다 하나씩 있는 메뉴다 (예: "The First Sprout" / "Whispers of the Wilds")
"""
from src.colors import as_array, box_colors

SAME_COLOR = 60  # 글자색 차이가 이보다 작으면 같은 문단으로 볼 수 있다
SMALL_WORDS = {"a", "an", "the", "of", "and", "or", "in", "on", "at", "to", "for", "with", "by", "from", "'n'", "n"}


def _title_like(text):
    """짧고(6단어 이하), 문장부호로 끝나지 않고, of·the 같은 작은 단어 말고는 모두 대문자로 시작하면 제목 모양."""
    words = [w for w in text.split() if any(c.isalpha() for c in w)]
    if not words or len(words) > 6 or text.rstrip()[-1:] in ".,!?:;":
        return False
    return all(w[0].isupper() or not w[0].isalpha() for w in words if w.lower() not in SMALL_WORDS)


def _fits_under(last, line):
    l, t, r, b = line["box"]
    pl, pt, pr, pb = last["box"]
    h = pb - pt
    close = t - pb < 0.5 * h
    left_aligned = abs(l - pl) < 0.5 * h
    centered = abs((l + r) - (pl + pr)) / 2 < 0.5 * h
    long_enough = sum(any(c.isalpha() for c in w) for w in last["text"].split()) >= 3
    continues = line["text"].lstrip()[:1].islower()
    first_words = line["text"].split()[:3]
    key_value = any(w.endswith(":") for w in first_words)  # 예: "Nutrients: Vegetable"
    not_list_item = not line["text"].lstrip().startswith(("-", "•", "*", "—", "–")) and not key_value
    same_color = "fg" not in line or sum((a - b) ** 2 for a, b in zip(line["fg"], last["fg"])) ** 0.5 < SAME_COLOR
    titles = _title_like(last["text"]) and _title_like(line["text"])
    return (close and (left_aligned or centered) and (long_enough or continues) and not_list_item and same_color
            and not titles)


def _is_centered(boxes):
    """여러 줄의 가운데는 맞는데 왼쪽 끝은 들쭉날쭉하면 가운데 정렬 글이다."""
    if len(boxes) < 2:
        return False
    h = sum(b[3] - b[1] for b in boxes) / len(boxes)
    centers = [(b[0] + b[2]) / 2 for b in boxes]
    lefts = [b[0] for b in boxes]
    return max(centers) - min(centers) < 0.5 * h and max(lefts) - min(lefts) >= 0.5 * h


def group_paragraphs(lines, image=None):
    """[{"text", "box"}, ...] 줄 목록 → 같은 모양의 문단 목록. 문단 box는 줄 box를 모두 감싼다.
    image(캡처 화면)를 주면 글자색이 다른 줄은 묶지 않는다."""
    if image is not None:
        pixels = as_array(image)
        lines = [{**x, "fg": box_colors(pixels, x["box"])[1]} for x in lines]
    paragraphs = []  # 각 문단: {"lines": [줄, ...]}
    for line in sorted(lines, key=lambda x: x["box"][1]):
        for p in paragraphs:
            if _fits_under(p["lines"][-1], line):
                p["lines"].append(line)
                break
        else:
            paragraphs.append({"lines": [line]})

    result = []
    for p in paragraphs:
        boxes = [x["box"] for x in p["lines"]]
        result.append({
            "text": " ".join(x["text"].strip() for x in p["lines"]),
            "box": (min(b[0] for b in boxes), min(b[1] for b in boxes),
                    max(b[2] for b in boxes), max(b[3] for b in boxes)),
            "line_height": sum(b[3] - b[1] for b in boxes) / len(boxes),  # 화면에 그릴 글자 크기의 기준
            "centered": _is_centered(boxes),  # 원문이 가운데 정렬이면 번역도 가운데에 쓴다
        })
    # 버튼·제목처럼 혼자 있는 짧은 한 줄은 가운데에 쓴다.
    # 단, 왼쪽 끝이 같은 다른 줄이 있으면(툴팁·목록처럼 왼쪽 정렬) 그대로 왼쪽에 쓴다.
    for p in result:
        l, t, r, b = p["box"]
        h = b - t
        alone = not any(abs(q["box"][0] - l) < 0.5 * h for q in result if q is not p)
        if len(p["text"].split()) <= 3 and p["line_height"] >= h * 0.8 and alone:
            p["centered"] = True
    return result

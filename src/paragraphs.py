"""T1.3b: 화면에서 줄이 바뀌어 잘린 문장을 한 문단으로 다시 묶는다.

OCR은 화면에 보이는 줄마다 따로 돌려준다. 그대로 번역하면 문장이 잘려 뜻이 이상해진다.
아래 조건을 모두 만족하면 "같은 문단의 다음 줄"로 본다.
  1. 바로 위 줄과 세로 간격이 좁다 (줄 높이의 절반 미만)
  2. 왼쪽 끝이 맞거나(왼쪽 정렬), 가운데가 맞는다(가운데 정렬)
  3. 위 줄이 3단어 이상이거나, 아래 줄이 소문자로 시작한다 (문장이 이어진다는 뜻).
     짧은 제목·메뉴 항목 아래에 다른 글이 붙는 것을 막는다
  4. 목록 기호(-, •, *)로 시작하지 않는다
"""


def _fits_under(last, line):
    l, t, r, b = line["box"]
    pl, pt, pr, pb = last["box"]
    h = pb - pt
    close = t - pb < 0.5 * h
    left_aligned = abs(l - pl) < 0.5 * h
    centered = abs((l + r) - (pl + pr)) / 2 < 0.5 * h
    long_enough = sum(any(c.isalpha() for c in w) for w in last["text"].split()) >= 3
    continues = line["text"].lstrip()[:1].islower()
    not_list_item = not line["text"].lstrip().startswith(("-", "•", "*", "—", "–"))
    return close and (left_aligned or centered) and (long_enough or continues) and not_list_item


def group_paragraphs(lines):
    """[{"text", "box"}, ...] 줄 목록 → 같은 모양의 문단 목록. 문단 box는 줄 box를 모두 감싼다."""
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
        })
    return result

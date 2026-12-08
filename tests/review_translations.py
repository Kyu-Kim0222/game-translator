"""번역 품질 검토용: 한 폴더의 스크린샷을 모두 읽고 번역해서, 원문·번역 표를 만든다.

실행: python tests/review_translations.py tests/fixtures/minecraft minecraft
결과: tests/review_<프로필>.md  (사람이 읽고 뜻이 맞는지, 자연스러운지 판단한다)
"""
import sys
import time
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.ocr import read_lines  # noqa: E402
from src.paragraphs import group_paragraphs  # noqa: E402
from src.text_filter import lines_to_translate  # noqa: E402
from src.translator import load_profile, translate  # noqa: E402

folder, name = Path(sys.argv[1]), sys.argv[2]
profile = load_profile(name)
out, count, start = [f"# 번역 검토: {name}", ""], 0, time.time()
for image in sorted(folder.glob("*.png")):
    out += [f"## {image.name}", "", "| 원문 | 번역 |", "|---|---|"]
    for p in group_paragraphs(lines_to_translate(read_lines(Image.open(image)))):
        ko = translate(p["text"], profile)
        out.append(f"| {p['text'].replace('|', '/')} | {ko.replace('|', '/')} |")
        count += 1
    out.append("")
out.insert(1, f"\n문단 {count}개, 문단당 평균 {(time.time() - start) / count:.1f}초\n")
path = Path(__file__).parent / f"review_{name}.md"
path.write_text("\n".join(out), encoding="utf-8")
print(f"문단 {count}개 →", path)

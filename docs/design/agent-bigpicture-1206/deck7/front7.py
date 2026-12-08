"""15~19쪽 믿집 화면 사진을 지금 dev 화면으로 바꿈. 틀 비율에 맞게 위에서부터 자름.

python front7.py <pptx> <날짜 예: 2026.12.07> <쪽:그림 png> ...
"""
import re
import sys
import tempfile
from pathlib import Path

from PIL import Image
from pptx import Presentation

PIC = {15: 584, 16: 646, 17: 654, 18: 689, 19: 724}
CAP = {15: 589, 16: 623, 17: 659, 18: 701, 19: 742}


def by_id(slide, sid):
    return next(sh for sh in slide.shapes if sh.name.split(";")[1] == str(sid))


def fit(png, ratio, tmp):
    im = Image.open(png).convert("RGB")
    h = min(im.height, round(im.width / ratio))
    out = Path(tmp) / (Path(png).stem + f"_{h}.png")
    im.crop((0, 0, im.width, h)).save(out)
    return out


def main(path, day, pairs):
    prs = Presentation(path)
    S = list(prs.slides)
    with tempfile.TemporaryDirectory() as tmp:
        for no, png in pairs:
            s = S[no - 1]
            pic = by_id(s, PIC[no])
            img = fit(png, pic.width / pic.height, tmp)
            _, rid = s.part.get_or_add_image_part(str(img))
            pic._element.blipFill.blip.rEmbed = rid
            cap = by_id(s, CAP[no])
            hit = 0
            for r in (r for p in cap.text_frame.paragraphs for r in p.runs):
                r.text, n = re.subn(r"2026\.12\.0\d", day, r.text)
                hit += n
            assert hit == 1, (no, cap.text_frame.text)
            print(no, img.name)
    prs.save(path)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], [(int(x.split(":", 1)[0]), x.split(":", 1)[1]) for x in a[2:]])

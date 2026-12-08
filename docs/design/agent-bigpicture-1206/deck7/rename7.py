"""합본: '공정 에이전트' → '공종 에이전트' (장 글 · 발표자 노트). python rename7.py <pptx>"""
import re
import sys

from pptx import Presentation

PAT = re.compile(r"공정(\s*)에이전트")
EXTRA = [("공정 칸만 늘림", "공종 칸만 늘림")]


def fix(text):
    t = PAT.sub(r"공종\1에이전트", text)
    for a, b in EXTRA:
        t = t.replace(a, b)
    return t


def main(path):
    prs = Presentation(path)
    n = 0
    for s in prs.slides:
        frames = [sh.text_frame for sh in s.shapes if sh.has_text_frame]
        frames += [c.text_frame for sh in s.shapes if sh.has_table for r in sh.table.rows for c in r.cells]
        if s.has_notes_slide:
            frames.append(s.notes_slide.notes_text_frame)
        for tf in frames:
            for pa in tf.paragraphs:
                for r in pa.runs:
                    new = fix(r.text)
                    if new != r.text:
                        r.text, n = new, n + 1
    prs.save(path)
    print("바꾼 글 묶음", n)


if __name__ == "__main__":
    main(sys.argv[1])

"""최종발표 PPT의 에이전트 플로우 장만 새 장으로 바꾼다.

python into_final.py <최종발표.pptx> <출력.pptx>
- '05  에이전트 플로우' 장을 지우고 그 자리에 새 장(NN.html)을 넣는다. 다른 장의 내용은 그대로.
- 에이전트 부록은 넣지 않는다 (12/6).
- 에이전트 장이 늘어난 만큼 뒤쪽 장의 쪽 번호만 밀어 준다.
"""

import re
import sys

from pptx import Presentation
from pptx.oxml.ns import qn

from build import HERE
from notes import NOTES
from pptx.dml.color import RGBColor

from topptx import BG, add_box, add_img, add_line, add_text, extract

PAGE_RE = re.compile(r"\d{1,3}")


def texts(slide):
    return "".join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame)


def page_shape(slide):
    for sh in slide.shapes:
        if sh.has_text_frame and PAGE_RE.fullmatch(sh.text_frame.text.strip()) and sh.top > 914400 * 6.8:
            return sh
    return None


def set_text(shape, value):
    runs = [r for p in shape.text_frame.paragraphs for r in p.runs]
    runs[0].text = value
    for r in runs[1:]:
        r.text = ""


def fill(slide, data):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor(*BG)
    for bx in data["boxes"]:
        add_box(slide, bx)
    for im in data["imgs"]:
        add_img(slide, im)
    for tx in data["texts"]:
        add_text(slide, tx)
    for ln in data["lines"]:
        add_line(slide, ln)


def relabel_appendix(data, i, total, page):
    for tx in data["texts"]:
        for ln in tx["lines"]:
            for rn in ln["runs"]:
                t = rn["t"].replace("\xa0", " ")
                if re.match(r"05\s+에이전트 플로우\s+\|\s+부록", t):
                    rn["t"] = f"10  부록  |  에이전트 {i}/{total}"
                elif re.fullmatch(r"부록 \d+", t):
                    rn["t"] = str(page)
                elif t.startswith("A. "):
                    rn["t"] = t[3:]


def main(src, out):
    prs = Presentation(src)
    lst = prs.slides._sldIdLst
    ids = list(lst)
    agent = [k for k, s in enumerate(prs.slides) if texts(s).lstrip().startswith("05  에이전트 플로우")]
    assert agent == list(range(agent[0], agent[-1] + 1)), "에이전트 장이 이어져 있지 않음"
    first, last = agent[0], agent[-1]
    old_pages = int(page_shape(prs.slides[first]).text_frame.text)

    main_stems = [p.stem for p in sorted(HERE.glob("[0-9][0-9].html"))]
    app_stems = []  # 에이전트 부록은 빼기로 함 (12/6)
    shift = len(main_stems) - len(agent)

    # 뒤쪽 장 쪽 번호만 밀기
    for k in range(last + 1, len(ids)):
        sh = page_shape(prs.slides[k])
        if sh is not None:
            set_text(sh, str(int(sh.text_frame.text) + shift))
    last_page = max(int(page_shape(s).text_frame.text) for s in prs.slides if page_shape(s) is not None)

    blank = next(lay for lay in prs.slide_layouts if lay.name.upper() == "BLANK")
    new_main = []
    for n, stem in enumerate(main_stems):
        data = extract(HERE / f"{stem}.html")
        for tx in data["texts"]:
            for ln in tx["lines"]:
                for rn in ln["runs"]:
                    if rn["t"] == stem:
                        rn["t"] = str(old_pages + n)
        s = prs.slides.add_slide(blank)
        fill(s, data)
        s.notes_slide.notes_text_frame.text = NOTES[stem].strip()
        new_main.append(lst[-1])
    for i, stem in enumerate(app_stems, 1):
        data = extract(HERE / f"{stem}.html")
        relabel_appendix(data, i, len(app_stems), last_page + i)
        s = prs.slides.add_slide(blank)
        fill(s, data)
        s.notes_slide.notes_text_frame.text = NOTES[stem].strip()

    # 기존 에이전트 장 빼기 (새 장을 먼저 더해야 장 파일 이름이 겹치지 않음)
    for sid in ids[first:last + 1]:
        prs.part.drop_rel(sid.get(qn("r:id")))
        lst.remove(sid)

    # 새 본편 장을 원래 자리로 옮기기
    for k, el in enumerate(new_main):
        lst.remove(el)
        lst.insert(first + k, el)
    # 부록 '단계별 상세 1/6~6/6' 빼기, 뒤 부록 쪽 번호 당기기, 부록 표지 문구 맞추기
    slides = list(prs.slides)
    drop = [k for k, s in enumerate(slides) if texts(s).lstrip().startswith("10  부록  |  단계별 상세")]
    if drop:
        for k in range(drop[-1] + 1, len(slides)):
            sh = page_shape(slides[k])
            if sh is not None:
                set_text(sh, str(int(sh.text_frame.text) - len(drop)))
        for s in slides:
            for sh in s.shapes:
                if sh.has_text_frame:
                    for para in sh.text_frame.paragraphs:
                        for r in para.runs:
                            if "단계별 상세 · " in r.text:
                                r.text = r.text.replace("단계별 상세 · ", "")
        ids = list(lst)
        for k in drop:
            prs.part.drop_rel(ids[k].get(qn("r:id")))
            lst.remove(ids[k])
    prs.save(out)
    print(f"에이전트 {len(agent)}장 → {len(main_stems)}장, 뒤쪽 쪽 번호 +{shift}, 부록 {len(app_stems)}장 추가, 단계별 상세 {len(drop)}장 뺌, 전체 {len(lst)}장")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

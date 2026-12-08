"""build.py가 만든 HTML 장을 편집되는 PPTX 도형으로 옮긴다.

python topptx.py <팀 PPT 경로> <출력.pptx>
- 팀 PPT의 테마 · 장 크기(13.33 × 7.5인치)를 그대로 쓰고, 기존 장은 빼고 새 장만 넣는다.
- 1px = 1/144인치(1920px → 13.33인치), 글자 px × 0.5 = pt.
"""

import base64
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlparse

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

from build import CHROME, HERE
from notes import NOTES

PX = 914400 / 144
FONT = "Noto Sans KR"
BG = (250, 249, 246)  # 최종발표 PPT 바탕 #FAF9F6
JS = (HERE / "extract.js").read_text(encoding="utf-8")


def emu(v):
    return Emu(int(round(v * PX)))


def rgb(c, o=1.0):
    r, g, b, a = c
    a *= o
    return RGBColor(*[int(round(v * a + w * (1 - a))) for v, w in zip((r, g, b), BG)])


def extract(html: Path):
    src = html.read_text(encoding="utf-8").replace("</body>", f"<script>{JS}</script></body>")
    tmp = html.with_name(f"_x_{html.name}")
    tmp.write_text(src, encoding="utf-8")
    try:
        r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--window-size=1920,1080",
                            "--force-device-scale-factor=1", "--dump-dom", tmp.as_uri()],
                           capture_output=True, check=True)
    finally:
        tmp.unlink()
    m = re.search(rb'<pre id="__out">([A-Za-z0-9+/=]+)</pre>', r.stdout)
    return json.loads(base64.b64decode(m.group(1)).decode("utf-8"))


def no_line(sh):
    sh.line.fill.background()


def rect(slide, x, y, w, h, fill):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(x), emu(y), emu(w), emu(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    no_line(sh)
    sh.shadow.inherit = False
    return sh


def add_box(slide, bx):
    x, y, w, h, o = bx["x"], bx["y"], bx["w"], bx["h"], bx["o"]
    sides = bx["bd"]
    live = {k: s for k, s in sides.items() if s["w"] > 0 and s["st"] != "none"}
    same = len(live) == 4 and len({(s["w"], tuple(s["c"]), s["st"]) for s in live.values()}) == 1
    bg = bx["bg"] if bx["bg"] and bx["bg"][3] > 0 else None
    if same:
        s = sides["t"]
        sw = s["w"]
        sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(x + sw / 2), emu(y + sw / 2), emu(w - sw), emu(h - sw))
        if bg:
            sh.fill.solid()
            sh.fill.fore_color.rgb = rgb(bg, o)
        else:
            sh.fill.background()
        sh.line.color.rgb = rgb(s["c"], o)
        sh.line.width = Emu(int(sw * PX))
        if s["st"] == "dashed":
            ln = sh.line._get_or_add_ln()
            d = etree.SubElement(ln, qn("a:prstDash"))
            d.set("val", "dash")
        sh.shadow.inherit = False
        return
    if bg:
        rect(slide, x, y, w, h, rgb(bg, o))
    for k, s in live.items():
        c = rgb(s["c"], o)
        if k == "t":
            rect(slide, x, y, w, s["w"], c)
        elif k == "b":
            rect(slide, x, y + h - s["w"], w, s["w"], c)
        elif k == "l":
            rect(slide, x, y, s["w"], h, c)
        else:
            rect(slide, x + w - s["w"], y, s["w"], h, c)


def add_text(slide, tx):
    lines = tx["lines"]
    x, y = tx["x"], tx["y"]
    w = tx["w"] * 1.04 + 6
    if tx["align"] == "center":
        x -= (w - tx["w"]) / 2
    elif tx["align"] in ("right", "end"):
        x -= w - tx["w"]
    tb = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(tx["h"]))
    tf = tb.text_frame
    tf.word_wrap = False
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    pitch = None
    if len(lines) > 1:
        pitch = (lines[-1]["y"] - lines[0]["y"]) / (len(lines) - 1)
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {"center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT, "end": PP_ALIGN.RIGHT}.get(tx["align"], PP_ALIGN.LEFT)
        p.space_before = p.space_after = Pt(0)
        if pitch:
            p.line_spacing = Pt(pitch * 0.5)
        for rn in ln["runs"]:
            r = p.add_run()
            r.text = rn["t"]
            f = r.font
            f.name = FONT
            f.size = Pt(round(rn["s"] * 0.5 * 2) / 2)
            f.bold = rn["bold"]
            f.color.rgb = rgb(rn["col"], rn["o"])
            rpr = r._r.get_or_add_rPr()
            for tag in ("a:ea",):
                e = rpr.find(qn(tag))
                if e is None:
                    e = etree.SubElement(rpr, qn(tag))
                e.set("typeface", FONT)


def add_line(slide, ln):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, emu(ln["x1"]), emu(ln["y1"]), emu(ln["x2"]), emu(ln["y2"]))
    c.line.color.rgb = rgb(ln["col"])
    c.line.width = Emu(int(ln["w"] * PX))
    lnx = c.line._get_or_add_ln()
    if ln["dash"]:
        etree.SubElement(lnx, qn("a:prstDash")).set("val", "dash")
    if ln["arrow"]:
        t = etree.SubElement(lnx, qn("a:tailEnd"))
        t.set("type", "triangle")
        t.set("w", "med")
        t.set("len", "med")


def add_img(slide, im):
    path = Path(unquote(urlparse(im["src"]).path.lstrip("/")))
    slide.shapes.add_picture(str(path), emu(im["x"]), emu(im["y"]), emu(im["w"]), emu(im["h"]))


def drop_slides(prs):
    lst = prs.slides._sldIdLst
    for sid in list(lst):
        prs.part.drop_rel(sid.get(qn("r:id")))
        lst.remove(sid)


def main(team, out):
    stems = [p.stem for p in sorted(HERE.glob("[0-9][0-9].html"))] + \
            [p.stem for p in sorted(HERE.glob("A[0-9].html"), key=lambda p: int(p.stem[1:]))]
    prs = Presentation(team)
    drop_slides(prs)
    blank = next(l for l in prs.slide_layouts if l.name.upper() == "BLANK")
    for stem in stems:
        data = extract(HERE / f"{stem}.html")
        s = prs.slides.add_slide(blank)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = RGBColor(*BG)
        for bx in data["boxes"]:
            add_box(s, bx)
        for im in data["imgs"]:
            add_img(s, im)
        for tx in data["texts"]:
            add_text(s, tx)
        for ln in data["lines"]:
            add_line(s, ln)
        if NOTES.get(stem):
            s.notes_slide.notes_text_frame.text = NOTES[stem].strip()
        print(stem, len(data["boxes"]), len(data["texts"]), len(data["lines"]))
    prs.save(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

"""합본 7차 고치기: 5~7쪽 집값 막대 숫자, 13쪽 ✓ · 제목 강조, 뒷부분 바탕 · 모서리 '+'를 앞쪽에 맞춤.

python fix7.py <합본.pptx> <출력.pptx>
"""
import copy
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor

HERE = Path(__file__).resolve().parent
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
BG = "F8F5EE"  # 앞쪽(정석 판) 바탕
# 내 장(시연 영상 + 6차): 장 표지 · Q&A는 정석 판이라 뺌
MINE = [21, *range(23, 35), *range(36, 40), *range(41, 50), *range(51, 55), *range(56, 60), *range(62, 68)]


def shape(slide, sid):
    return next(sh for sh in slide.shapes if sh.shape_id == sid)


def main(src, out):
    prs = Presentation(src)
    S = list(prs.slides)

    # 1. 5~7쪽 집값 막대 (세 장이 같은 그림 하나를 씀)
    chart = (HERE.parent / "deck5" / "chart_new.png").read_bytes()
    for i, sid in ((5, 207), (6, 248), (7, 289)):
        sh = shape(S[i - 1], sid)
        rid = sh._element.xpath(".//a:blip/@r:embed")[0]
        sh.part.related_part(rid)._blob = chart

    # 2. 13쪽 믿집 줄: 보라 ✔ 문단 → 글 앞 갈색 ✓, 제목 강조 띠 → 갈색 글자
    tbl = shape(S[12], 558).table
    for c in list(tbl.rows[6].cells)[1:]:
        tb = c._tc.find(A + "txBody")
        ps = tb.findall(A + "p")
        assert ps[0].findtext(f".//{A}t") == "✔"
        tb.remove(ps[0])
        r = ps[1].find(A + "r")
        chk = copy.deepcopy(r)
        chk.find(A + "t").text = "✓ "
        rpr = chk.find(A + "rPr")
        for sf in rpr.findall(A + "solidFill"):
            rpr.remove(sf)
        sf = etree.SubElement(rpr, A + "solidFill")
        etree.SubElement(sf, A + "srgbClr").set("val", "44392C")
        rpr.insert(0, sf)
        r.addprevious(chk)
    t = shape(S[12], 552)
    for h in list(t._element.iter(A + "highlight")):
        h.getparent().remove(h)
    for r in t.text_frame.paragraphs[0].runs:
        if r.text.startswith("믿집은"):
            r.font.color.rgb = RGBColor.from_string("615442")

    # 3. 내 장 바탕 · 모서리 '+' (5쪽의 선 8개를 복사)
    marks = [shape(S[4], sid)._element for sid in range(214, 222)]
    for k in MINE:
        s = S[k - 1]
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = RGBColor.from_string(BG)
        tree = s.shapes._spTree
        nid = max(int(e.get("id")) for e in tree.iter(P + "cNvPr")) + 1
        for m in marks:
            el = copy.deepcopy(m)
            el.find(f".//{P}cNvPr").set("id", str(nid))
            nid += 1
            tree.insert_element_before(el, "p:extLst")
    prs.save(out)
    print("ok", len(MINE))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

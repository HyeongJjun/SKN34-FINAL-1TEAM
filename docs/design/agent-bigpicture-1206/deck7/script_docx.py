"""발표 대본 + Q&A 대비 Word(10쪽 이내). 대본은 PPT 노트, Q&A는 study.py와 같은 내용.

python script_docx.py <pptx> <out.docx>
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from pptx import Presentation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from study import FLOW, QA, split_note  # noqa: E402

FONT = "맑은 고딕"
BROWN = RGBColor(0x8A, 0x5A, 0x2B)
GRAY = RGBColor(0x77, 0x77, 0x77)
HEAD_FILL = "EFE8DC"

CHAPTERS = [
    (1, 11, "01 프로젝트 소개 및 목적"),
    (13, 13, "02 프로젝트 차별점"),
    (15, 19, "03 서비스 소개 및 주요기능"),
    (20, 21, "04 시연"),
    (23, 33, "05 에이전트 플로우"),
    (35, 38, "06 데이터"),
    (40, 50, "07 성능 평가"),
    (52, 56, "08 한계 및 향후 발전 · 마무리"),
]

EXTRA_QA = [
    ("부록에서 자주 나올 질문", [
        ("만들면서 가장 어려웠던 점은요?",
         "데이터입니다. 인테리어는 신고가 없어 공공 가격 데이터가 없습니다. 공공 기준(표준품셈 · 일위대가)으로 시작했지만 두 자료가 같은 품셈에서 나와 차이가 0.2%뿐이었고, 테스트 중 같은 집이 화면마다 437만 · 360만 · 260만 원으로 보였습니다. 업체 견적서 235건 시장 단가 하나로 기준을 통일해 해결했습니다.", "62~64"),
        ("DB는 어떻게 설계했나요?",
         "공사 한 건을 가운데 두고, 업체를 고르면 실측, 업체를 확정하면 거래가 생기고 그 아래에 공정표와 최종견적서가 붙습니다. 금액은 원 단위 정수로 저장하고, 고유성 · 참조 · 값 범위는 DB 제약으로 지킵니다.", "60"),
        ("동시에 같은 요청이 두 번 오면요?",
         "상태는 기능별 서비스 한 곳에서만 바꾸고, 조건부 업데이트가 한 행이 아니면 409로 막습니다. 업체 날짜 제안과 고객 수락도 공정표 버전을 확인해서 충돌하면 409입니다.", "-"),
        ("시장 규모 숫자는 어디서 나왔나요?",
         "기사와 공공 통계 기준이고 부록 69 · 70쪽에 출처를 모아 두었습니다. 경쟁 서비스 조건은 소개 기사와 앱스토어 설명 기준이라, 세부 조건은 최신 약관에서 다시 확인하겠습니다.", "69 · 70"),
    ]),
]

NUMS = [
    ("수도권 아파트 평균 매매가", "4.0억 → 9.0억, 10년 새 2.2배 (KB)", "5"),
    ("서울 매매 중 준공 30년 넘은 집", "20.3% → 23.8%, 10년 이하 신축 14.6%", "6"),
    ("숨고 부분 인테리어 요청", "93.4만 → 175.8만 (+88%), 이유 1위 비용 최소화 57.6%", "7"),
    ("직접 하기 어려운 이유", "완성도 44.2% · 정보 부족 20.5% · 과정 관리 12.1%", "10"),
    ("업체 견적서", "235건 · 27곳 · 가운데 31평 · 3,222줄", "35"),
    ("단가 예", "도배 인건비 30만/품 · 목공 인건비 35만/품 · 강마루 12만/평", "37"),
    ("의도 분류 held-out", "0.970 (LR ≥0.7 → 규칙), 바로 받은 80.6%는 1.000, 약 1ms", "44"),
    ("의도 분류 비교", "LR 0.940 · SVM 0.940 · KcELECTRA 0.966 (52ms) · Jev 0.881", "44 · 68"),
    ("사람 문장", "LR 0.615 → 0.699 (빈틈 보강 128문장)", "43 · 65"),
    ("지식 검색", "2,154조각 · 질문 90 · hit@5 0.593 → 0.741 (held-out 30)", "45 · 46"),
    ("마루 에이전트", "근거에 맞는 답 14 → 44/60, 모름 42 → 11, $0.13 · 문항당 5.8초", "48"),
    ("LLM 판정 (held-out)", "지어낸 숫자 · 업체 추천 · 하자 단정 0건, 문장 받침 41/41", "48"),
    ("도배 에이전트", "맞는 답 6 → 22/36, 지어낸 사실 3 → 0", "49"),
    ("목공 에이전트", "근거 없음 2/3 → 출처 붙여 답 3/3, 테스트 240개", "50"),
    ("금액 기준 통일", "437만 · 360만 · 260만 → 437만 8천 원 하나, '20.9% 낮아요'", "64"),
]


def set_font(run, size=None, bold=None, color=None):
    run.font.name = FONT
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), FONT)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color


def para(doc, text="", size=9.5, bold=False, color=None, before=0, after=0, indent=None, align=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before, pf.space_after, pf.line_spacing = Pt(before), Pt(after), 1.08
    if indent is not None:
        pf.left_indent = Mm(indent)
    if align:
        p.alignment = align
    if text:
        set_font(p.add_run(text), size, bold, color)
    return p


def add(p, text, size=9.5, bold=False, color=None):
    set_font(p.add_run(text), size, bold, color)


def shade(cell, fill):
    tcpr = cell._element.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), fill)
    tcpr.append(sh)


def table(doc, head, rows, widths, size=8.5):
    t = doc.add_table(rows=1, cols=len(head))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(head):
        c = t.rows[0].cells[i]
        shade(c, HEAD_FILL)
        c.paragraphs[0].paragraph_format.space_after = Pt(0)
        add(c.paragraphs[0], h, size, True)
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            add(p, str(v), size, bool(r and r[0] == "합계"))
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Mm(w)
    return t


def h1(doc, text):
    p = para(doc, text, 13, True, BROWN, before=6, after=3)
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    for k, v in (("val", "single"), ("sz", "8"), ("space", "1"), ("color", "8A5A2B")):
        b.set(qn(f"w:{k}"), v)
    bdr.append(b)
    p._p.get_or_add_pPr().append(bdr)
    return p


def secs_of(head):
    m = re.search(r"(\d+):(\d\d)\s*$", head)
    return int(m.group(1)) * 60 + int(m.group(2)) if m else 0


def mmss(s):
    return f"{s // 60}:{s % 60:02d}"


def main(pptx, out):
    S = list(Presentation(pptx).slides)
    notes = {i: (s.notes_slide.notes_text_frame.text if s.has_notes_slide else "") for i, s in enumerate(S, 1)}

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.top_margin = sec.bottom_margin = Mm(14)
    sec.left_margin = sec.right_margin = Mm(16)
    st = doc.styles["Normal"]
    st.font.name, st.font.size = FONT, Pt(9.5)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    # 쪽 번호
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        r = fp.add_run()
        set_font(r, 8, color=GRAY)
        if kind:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), kind)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = txt
        r._r.append(e)

    # 제목
    para(doc, "믿집 최종발표 대본 · Q&A 대비", 18, True, after=2)
    para(doc, "SKN34 FINAL 1팀 | 발표 2026.12.08 | 슬라이드 70장 (본문 1~56쪽, 부록 57~70쪽)", 9, color=GRAY, after=4)

    # 1. 흐름
    h1(doc, "1. 발표 흐름")
    rows, total = [], 0
    for rng, name, _, line in FLOW:
        a, _, b = rng.partition("~")
        s = sum(secs_of(split_note(notes[k])[0]) for k in range(int(a), int(b or a) + 1) if notes.get(k))
        total += s
        rows.append((rng, name, mmss(s) if s else "-", line))
    rows.append(("합계", "", f"{total // 60}분 {total % 60}초", "영상 7분 5초 포함, 부록은 시간에 넣지 않음"))
    table(doc, ["쪽", "장", "시간", "한 줄 요약"], rows, [14, 38, 18, 108])
    para(doc, "장 표지(3 · 12 · 14 · 22 · 34 · 39 · 51 · 57쪽)는 말 없이 넘김. [클릭]은 애니메이션, 21쪽 영상은 눌러서 전체 화면 재생.",
         8.5, color=GRAY, before=2)

    # 2. 대본
    h1(doc, "2. 대본")
    for lo, hi, chap in CHAPTERS:
        csec = sum(secs_of(split_note(notes[k])[0]) for k in range(lo, hi + 1) if notes.get(k))
        p = para(doc, before=5, after=1)
        add(p, chap, 11, True, BROWN)
        if csec:
            add(p, f"   {mmss(csec)}", 9, color=GRAY)
        for i in range(lo, hi + 1):
            t = notes.get(i, "").strip()
            if not t:
                continue
            head, _, say = split_note(t)
            name = re.sub(r",?\s*\d+:\d\d\s*$", "", head).strip() or "Q&A"
            sec_ = secs_of(head)
            p = para(doc, before=3, after=0)
            add(p, f"{i}쪽 ", 9.5, True, BROWN)
            add(p, name, 9.5, True)
            if sec_:
                add(p, f"  ({mmss(sec_)})", 8.5, color=GRAY)
            for line in say.splitlines():
                line = line.strip()
                if not line or line == "[넘김]":
                    continue
                p = para(doc, indent=3)
                m = re.match(r"^(\[[^\]]+\]|\([^)]*\))\s*(.*)$", line)
                if m:
                    add(p, m.group(1) + " ", 8.5, True, GRAY)
                    if m.group(2):
                        add(p, m.group(2))
                else:
                    add(p, line)

    # 3. Q&A
    h1(doc, "3. Q&A 대비")
    p = para(doc, after=3)
    add(p, "답하는 요령: ", 9, True)
    add(p, "30초 안에 결론 먼저. 한계를 물으면 숨기지 말고 인정 → 어떻게 막는지 → 다음 단계 순서. "
           "모르는 건 \"확인해서 따로 말씀드리겠습니다\". 관련 쪽은 부록에서 바로 띄울 쪽.", 9)
    for cat, items in QA + EXTRA_QA:
        para(doc, cat, 10.5, True, BROWN, before=4, after=1)
        for q, a, src in items:
            para(doc, f"Q. {q}", 9.5, True, before=2)
            p = para(doc, indent=3)
            add(p, a)
            if src and src != "-":
                add(p, f"  (→ {src.replace(' 영상', '쪽 영상') if '영상' in src else src + '쪽'})", 8, color=GRAY)

    # 4. 숫자
    h1(doc, "4. 외울 숫자")
    table(doc, ["무엇", "숫자", "쪽"], NUMS, [42, 120, 16])

    doc.save(out)
    print("ok", out)


if __name__ == "__main__":
    main(*sys.argv[1:3])

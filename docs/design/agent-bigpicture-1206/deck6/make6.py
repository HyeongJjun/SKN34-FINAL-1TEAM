"""5차 → 6차 초안: 27쪽 뒤 멘토 피드백 반영 · 수치 통일.

python make6.py <5차.pptx> <6차.pptx>
- 새 장(build6.py HTML)으로 바꿈: 40 · 41 · 42 · 53(52와 합침) · 55 · 47, 61 뒤에 확장 그림 1장 더함
- 43 · 44(단가표 · 계산) · 52(전체 표) → 부록, 46 · 47(에이전트 평가)은 성능 평가 맨 뒤로
- 58쪽에 '왜 중앙값' 한 줄, 쪽 번호 다시 매김
"""

import copy
import sys
from pathlib import Path

from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Inches

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "deck4"))
from into_final import fill, page_shape, set_text  # noqa: E402
from topptx import extract  # noqa: E402

from notes6 import NOTES  # noqa: E402

# 5차 장 순서(1부터) 기준 새 순서. 문자열은 새 장.
ORDER = (list(range(1, 37))
         + ["d40", "d41", "d42", 42]                      # 06 데이터 6 → 4장
         + [45, 46, 47, 48, "a53", 51, "r55", 43, "e47"]   # 07 의도 분류 → 검색 → 에이전트 평가
         + [53, 54, 55, 56]                                # 08 트러블슈팅
         + [57, "x61", 58, 59]                             # 09 확장성 · 수익 · 결론
         + [60, 61, 62, 40, 41, 49, 63, 64])               # Q&A · 부록
DROP = [37, 38, 39, 44, 50, 52]


def shape(slide, sid):
    return next(sh for sh in slide.shapes if sh.shape_id == sid)


def replace_in_runs(sh, old, new):
    for p in sh.text_frame.paragraphs:
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                return True
    return False


def main(src, out):
    prs = Presentation(src)
    lst = prs.slides._sldIdLst
    old = list(lst)
    S = list(prs.slides)

    # 글 고치기 (5차 장 번호 기준)
    set_text(shape(S[39], 1301), "10  부록  |  시장 단가표")
    set_text(shape(S[40], 1366), "10  부록  |  수량 계산")
    set_text(shape(S[48], 1642), "10  부록  |  의도 분류 전체 결과")
    set_text(shape(S[42], 1413), "07  성능 평가  |  에이전트 평가 방법")
    assert replace_in_runs(shape(S[60], 2126), "시스템 아키텍처 · 출처", "시스템 아키텍처 · 상세 표 · 출처")
    toc = [sh for sh in S[1].shapes if sh.has_text_frame and sh.text_frame.text.strip() == "시스템 아키텍처, 출처"]
    assert len(toc) == 1
    set_text(toc[0], "시스템 아키텍처, 상세 표, 출처")

    # 58쪽: 결과 칸을 복사해 '왜 중앙값' 줄
    s58 = S[54]
    res = shape(s58, 1965)
    el = copy.deepcopy(res._element)
    s58.shapes._spTree.insert_element_before(el, "p:extLst")
    row = s58.shapes[-1]
    row.top, row.height = Inches(6.08), Inches(0.66)
    runs = [r for p in row.text_frame.paragraphs for r in p.runs]
    runs[0].text = "왜 중앙값  "
    runs[1].text = "업체 한 곳 값은 튐 → 235건을 줄 세운 가운데 값을 기준으로 (평균보다 덜 흔들림)"
    for r in runs[2:]:
        r.text = ""
    nt = S[54].notes_slide.notes_text_frame
    nt.text = nt.text.replace("[넘김]", "왜 중앙값을 썼는지 덧붙이면, 업체 한 곳의 값은 튀기 때문에 235건을 줄 세운 가운데 값을 기준으로 삼았습니다.\n[넘김]", 1)

    # 새 장 더하기
    blank = next(lay for lay in prs.slide_layouts if lay.name.upper() == "BLANK")
    new = {}
    for stem in [x for x in ORDER if isinstance(x, str)]:
        data = extract(HERE / f"{stem}.html")
        for tx in data["texts"]:
            for ln in tx["lines"]:
                for rn in ln["runs"]:
                    if rn["t"] == stem:
                        rn["t"] = "0"
        s = prs.slides.add_slide(blank)
        fill(s, data)
        s.notes_slide.notes_text_frame.text = NOTES[stem].strip()
        new[stem] = lst[-1]

    # 순서 다시 짜기, 바뀐 장 빼기
    for el in list(lst):
        lst.remove(el)
    for x in ORDER:
        lst.append(new[x] if isinstance(x, str) else old[x - 1])
    for k in DROP:
        prs.part.drop_rel(old[k - 1].get(qn("r:id")))

    # 쪽 번호: 37번째 장부터 자리 + 3
    for pos, s in enumerate(prs.slides, 1):
        if pos >= 37:
            sh = page_shape(s)
            if sh is not None:
                set_text(sh, str(pos + 3))
    prs.save(out)
    print(f"전체 {len(lst)}장")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

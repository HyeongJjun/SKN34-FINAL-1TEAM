"""합본에 목공 에이전트 결과 장 넣기 (50쪽 도배 결과 뒤 → 51쪽).

python mokgong7.py <합본.pptx>   → e51.html · e51.png, 합본을 고쳐 저장
자료: 이슈 #331 · PR #333 (2026.12.07, 실제 OpenAI 상담 전후 확인)
"""
import copy
import subprocess
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "deck6"))
sys.path.insert(0, str(HERE.parent / "deck4"))
from build6 import CHROME, page  # noqa: E402
from into_final import fill, page_shape, set_text  # noqa: E402
from topptx import extract  # noqa: E402

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
ROWS = [("문틀 · 몰딩 차이 비교", "직접 비교 부족", "직접 비교 3/3 (바꿔 말한 질문 포함)"),
        ("후속: 문짝만 긁혔을 때", "교체 여부 답 못함", "‘꼭 바꿀 필요 없음’ + 규격 · 경첩 확인"),
        ("몰딩 좋음 · 도배만 다시", "근거 없음 2/3", "유지 가능 + 출처 3/3"),
        ("같은 질문 공종 배정", "도배로만 2/3", "목공만 3/3")]

NOTE = """■ 핵심 (목공 에이전트 결과, 0:40)
· 답이 막히던 질문을 고치기 전 · 후로 실제 LLM(OpenAI)에 다시 돌려 확인
· 문틀 · 몰딩 차이: 직접 비교 부족 → 3/3 직접 비교
· 몰딩 유지 질문: 근거 없음 2/3 → 유지 가능 + 출처 3/3, 공종 배정 도배로만 2/3 → 목공만 3/3
· 관련 테스트 240개 통과, 12/7 배포 서버 화면에서 같은 질문 확인
■ 대본
목공 에이전트는 답이 막히던 질문을 고치기 전과 후로 실제 LLM에 다시 돌려 봤습니다. 문틀과 몰딩이 어떻게 다르냐는 질문에 처음에는 출처만 있고 직접 비교를 못 했는데, 고친 뒤에는 세 번 모두 직접 비교했습니다. 몰딩은 멀쩡하고 도배만 다시 하는 경우도 세 번 중 두 번 근거 없음으로 끝나던 것이, 세 번 모두 출처를 붙여 답했습니다. 다만 질문 몇 개를 세 번씩 돌린 확인이라, 마루나 도배처럼 문항 묶음으로 재는 건 다음 일입니다.
■ 근거
· 이슈 #331 · PR #333 (2026.12.07), 담당자 확인 전 초안
[넘김]"""


def html():
    tb = '<div class="h">질문</div><div class="h">고치기 전</div><div class="h">고친 뒤</div>'
    for q, a, b in ROWS:
        tb += f'<div class="k">{q}</div><div>{a}</div><div class="hl">{b}</div>'
    body = f"""
<div class="lab" style="left:100px; top:272px;">고치기 전 · 후 (같은 질문, 실제 OpenAI 상담 · 3회씩)</div>
<div class="t" style="left:100px; top:310px; width:1240px; grid-template-columns: 330px 300px 610px;">{tb}</div>
<div class="card blue" style="left:1400px; top:310px; width:420px; height:250px;"><div class="n">어떻게 고침</div><p>비교 질문을 ‘차이 설명’과 ‘교체 판단’으로 나눠 근거 찾기</p><p>현장 정보가 없는 교체 판단은 단정하지 않고 부분 답</p></div>
<div class="row" style="top:600px;"><strong>확인</strong>관련 테스트 240개 통과 · 12/7 배포 서버 고객 화면에서 같은 질문 · 바꿔 말한 질문 모두 답함</div>
<div class="row" style="top:690px;"><strong>약점</strong>질문 몇 개를 3회씩 확인 → 마루 · 도배처럼 문항 묶음 평가는 다음 일</div>
<div class="src">자료: 이슈 #331 · PR #333 (2026.12.07, 실제 OpenAI 상담 전후 확인) · 담당자 확인 전 초안</div>"""
    return page("e51", "07&nbsp; 성능 평가&nbsp; |&nbsp; 에이전트 평가 결과", "목공 에이전트: 근거 없음 2/3 → 직접 답 3/3",
                "답이 막히던 질문을 고치기 전 · 후로 실제 LLM에 다시 돌려 확인", body)


def main(path, maru=49):
    """maru: 마루 결과 장 쪽 번호 (1부터). 도배 장은 그 바로 뒤에 있어야 함."""
    no = maru + 2
    h = HERE / "e51.html"
    h.write_text(html(), encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--window-size=1920,1080", f"--screenshot={HERE / 'e51.png'}", h.as_uri()], capture_output=True, check=True)
    prs = Presentation(path)
    S = list(prs.slides)
    assert "도배 에이전트" in "".join(sh.text_frame.text for sh in S[maru].shapes if sh.has_text_frame)
    blank = next(lay for lay in prs.slide_layouts if lay.name.upper() == "BLANK")
    data = extract(h)
    for tx in data["texts"]:
        for ln in tx["lines"]:
            for rn in ln["runs"]:
                if rn["t"] == "e51":
                    rn["t"] = str(no)
    s = prs.slides.add_slide(blank)
    fill(s, data)
    s.notes_slide.notes_text_frame.text = NOTE
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = RGBColor.from_string("F8F5EE")
    tree = s.shapes._spTree
    nid = max(int(e.get("id")) for e in tree.iter(P + "cNvPr")) + 1
    for sh in S[maru].shapes:
        if sh.shape_type == 9 and sh.name.startswith("Google Shape"):
            el = copy.deepcopy(sh._element)
            el.find(f".//{P}cNvPr").set("id", str(nid))
            nid += 1
            tree.insert_element_before(el, "p:extLst")
    lst = prs.slides._sldIdLst
    el = lst[-1]
    lst.remove(el)
    lst.insert(maru + 1, el)
    nt = S[maru - 1].notes_slide.notes_text_frame
    nt.text = nt.text.replace("마루와 도배 두 공종으로", "마루 · 도배 · 목공 세 공종으로")
    for pos, sl in enumerate(prs.slides, 1):
        if pos >= no + 1:
            ps = page_shape(sl)
            if ps is not None and ps.text_frame.text.strip().isdigit():
                set_text(ps, str(pos))
    prs.save(path)
    print("장", len(prs.slides))


if __name__ == "__main__":
    main(sys.argv[1], *map(int, sys.argv[2:]))

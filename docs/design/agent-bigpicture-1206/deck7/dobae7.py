"""합본 7차에 도배 에이전트 평가 결과 장 넣기 (49쪽 마루 결과 뒤).

python dobae7.py <합본.pptx>   → e50.html · e50.png, 합본을 고쳐 저장
자료: Downloads/도배 에이전트 평가 보고서.pdf (2026.12.04, 내부 평가 기록)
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
VERS = ["초기", "해석 · 생성 통합", "조건부 분리 (채택)", "후속 실험 (안 씀)"]
ROWS = [("답변 적합성 ↑", ["6/36", "21/36", "22/36", "24/36"]),
        ("사실 오류 없는 답 ↑", ["27/36", "35/36", "36/36", "36/36"]),
        ("지어낸 사실 ↓", ["3/36", "0/36", "0/36", "0/36"]),
        ("공종 분류 오류 ↓", ["12/36", "7/36", "5/36", "7/36"]),
        ("되묻기 오류 ↓", ["6/27", "4/27", "3/27", "7/27"]),
        ("필수 조건 모두 충족 ↑", ["0/30", "8/30", "6/30", "6/30"]),
        ("응답 시간 (중간값)", ["3.04초", "5.15초", "4.62초", "5.44초"])]

NOTE = """■ 핵심 (도배 에이전트 평가 결과, 0:50)
· 실제 웹 챗봇 30문항 · 36턴, 같은 질문으로 버전 4개 비교
· 채택(조건부 분리): 답변 적합성 6/36 → 22/36, 사실 오류 없는 답 27/36 → 36/36, 지어낸 사실 3 → 0
· 공종 분류 오류 12 → 5, 되묻기 오류 6/27 → 3/27
· 대신 필수 조건 모두 충족은 8/30 → 6/30, 비용 약 19% 늘어 → 모든 지표가 앞선 건 아님
■ 대본
도배 에이전트는 실제 웹 챗봇에 같은 30문항, 36턴을 버전마다 넣어 비교했습니다. 처음에는 맞는 답이 36턴 중 6턴이었고, 질문 해석과 답 만들기를 나눈 지금 버전은 22턴입니다. 사실이 틀린 답은 없어졌고, 지어낸 사실도 0건입니다. 공종을 잘못 고르는 일과 이미 말한 걸 다시 묻는 일도 가장 적습니다. 다만 필요한 안내를 빠짐없이 다 한 문항은 30개 중 6개라, 확인 항목을 빠뜨리지 않게 하는 게 다음 숙제입니다.
■ 근거
· 도배 에이전트 평가 보고서 (2026.12.04, 내부 평가 기록 · 12/03 개선 전후 비교 · 12/04 통합 · 조건부 분리 · 후속 실험)
· 독립 중복 채점 · 별도 최종 검증 세트 · 운영 배포 없음
[넘김]"""


def html():
    tb = '<div class="h">지표</div>' + "".join(
        f'<div class="h r">{v}</div>' for v in VERS)
    for name, vals in ROWS:
        tb += f'<div class="k">{name}</div>' + "".join(
            f'<div class="r{" hl" if i == 2 else ""}">{v}</div>' for i, v in enumerate(vals))
    body = f"""
<div class="lab" style="left:100px; top:272px;">버전별 결과 (같은 30문항 · 36턴, 실제 웹 챗봇)</div>
<div class="t" style="left:100px; top:310px; width:1240px; grid-template-columns: 330px 160px 230px 270px 250px;">{tb}</div>
<div class="card blue" style="left:1400px; top:310px; width:420px; height:400px;"><div class="n">왜 조건부 분리</div><h3>질문 해석 → 근거 있을 때만 답 만들기</h3><p>공종 분류 · 되묻기 오류가 가장 적고 지어낸 사실 0</p><p style="color:var(--muted)">대신 필수 조건 충족 8 → 6, 비용 약 19%↑ → 모든 지표가 앞선 건 아님</p></div>
<div class="row" style="top:760px;"><strong>약점</strong>필요한 안내를 다 챙긴 문항 6/30 → 확인 항목 빠뜨림이 다음 숙제</div>
<div class="src">자료: 도배 에이전트 평가 보고서 (2026.12.04, 내부 평가 기록) · 중복 채점 · 별도 최종 검증 세트 없음</div>"""
    return page("e50", "07&nbsp; 성능 평가&nbsp; |&nbsp; 에이전트 평가 결과", "도배 에이전트: 맞는 답 6 → 22, 지어낸 사실 0",
                "같은 질문으로 버전 4개를 비교, 질문 해석과 답 만들기를 나눈 버전을 씀", body)


def main(path, maru=49):
    """maru: 마루 결과 장 쪽 번호 (1부터). 새 장은 그 뒤에 넣음."""
    no = maru + 1
    h = HERE / "e50.html"
    h.write_text(html(), encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--window-size=1920,1080", f"--screenshot={HERE / 'e50.png'}", h.as_uri()], capture_output=True, check=True)
    prs = Presentation(path)
    S = list(prs.slides)
    assert "마루 에이전트" in "".join(sh.text_frame.text for sh in S[maru - 1].shapes if sh.has_text_frame)
    blank = next(lay for lay in prs.slide_layouts if lay.name.upper() == "BLANK")
    data = extract(h)
    for tx in data["texts"]:
        for ln in tx["lines"]:
            for rn in ln["runs"]:
                if rn["t"] == "e50":
                    rn["t"] = str(no)
    s = prs.slides.add_slide(blank)
    fill(s, data)
    s.notes_slide.notes_text_frame.text = NOTE
    # 바탕 · 모서리 '+' (49쪽과 같게)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = RGBColor.from_string("F8F5EE")
    tree = s.shapes._spTree
    nid = max(int(e.get("id")) for e in tree.iter(P + "cNvPr")) + 1
    for sh in S[maru - 1].shapes:
        if sh.shape_type == 9 and sh.name.startswith("Google Shape"):
            el = copy.deepcopy(sh._element)
            el.find(f".//{P}cNvPr").set("id", str(nid))
            nid += 1
            tree.insert_element_before(el, "p:extLst")
    # 49쪽 뒤로 옮기기
    lst = prs.slides._sldIdLst
    el = lst[-1]
    lst.remove(el)
    lst.insert(maru, el)
    # 49쪽 노트: 마루 하나 → 마루 먼저
    nt = S[maru - 1].notes_slide.notes_text_frame
    nt.text = nt.text.replace("에이전트 평가는 마루 에이전트 하나로 보겠습니다.", "에이전트 평가는 마루와 도배 두 공종으로 보겠습니다. 먼저 마루입니다.")
    # 쪽 번호 51쪽부터 +1
    for pos, sl in enumerate(prs.slides, 1):
        if pos >= no + 1:
            ps = page_shape(sl)
            if ps is not None and ps.text_frame.text.strip().isdigit():
                set_text(ps, str(pos))
    prs.save(path)
    print("장", len(prs.slides))


if __name__ == "__main__":
    main(sys.argv[1], *map(int, sys.argv[2:]))

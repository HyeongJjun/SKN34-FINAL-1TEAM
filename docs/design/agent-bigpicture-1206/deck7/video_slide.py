"""합본용 시연 영상 장: HTML → 도형 장 하나짜리 vtmp.pptx (영상은 merge.ps1이 넣음).

python video_slide.py <6차.pptx>
"""
import subprocess
import sys
from pathlib import Path

from pptx import Presentation
from pptx.oxml.ns import qn

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "deck6"))
sys.path.insert(0, str(HERE.parent / "deck4"))
from build6 import CHROME, page  # noqa: E402
from into_final import fill  # noqa: E402
from topptx import extract  # noqa: E402

STEPS = [("01", "공사 고르기 · 집 정보"), ("02", "공정표 · 가견적"), ("03", "업체 고르기 · 실측 요청"),
         ("04", "실측 날짜 · 업체 견적서"), ("05", "견적 비교 · 업체 확정"), ("06", "공사 날짜 · 최종견적서")]

NOTE = """■ 핵심 (시연 영상, 11:16)
· 처음부터 최종견적서까지 한 번에
· 영상: 믿집-최종-v9-처음부터-최종견적서까지.mp4 (2026.12.06)

■ 대본
실제 화면으로 처음부터 최종견적서까지 보여 드리겠습니다.
[영상 재생 → 끝나면 넘김]"""


def main(src):
    steps = "".join(
        f'<div style="position:absolute; left:1150px; top:{300 + i * 100}px; width:670px; height:80px; border:2px solid var(--line); background:#fff; display:flex; align-items:center; gap:22px; padding:0 24px;">'
        f'<span style="font-size:22px; font-weight:800; color:var(--blue)">{n}</span><span style="font-size:25px; font-weight:800; color:var(--navy)">{t}</span></div>'
        for i, (n, t) in enumerate(STEPS))
    body = f"""
<div id="frame" style="position:absolute; left:100px; top:262px; width:979px; height:700px; background:#1C1C1E;"></div>
<div class="lab" style="position:absolute; left:1150px; top:262px; font-size:21px; font-weight:800; color:var(--muted)">영상 순서</div>
{steps}"""
    html = HERE / "v21.html"
    html.write_text(page("v21", "04&nbsp; 시연&nbsp; |&nbsp; 시연 영상", "처음부터 최종견적서까지",
                         "고객 화면 한 바퀴 · 업체 견적서 올리기 포함", body), encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--window-size=1920,1080", f"--screenshot={HERE / 'v21.png'}", html.as_uri()], capture_output=True, check=True)
    prs = Presentation(src)
    lst = prs.slides._sldIdLst
    for sid in list(lst):
        prs.part.drop_rel(sid.get(qn("r:id")))
        lst.remove(sid)
    blank = next(lay for lay in prs.slide_layouts if lay.name.upper() == "BLANK")
    data = extract(html)
    for tx in data["texts"]:
        for ln in tx["lines"]:
            for rn in ln["runs"]:
                if rn["t"] == "v21":
                    rn["t"] = "21"
    s = prs.slides.add_slide(blank)
    fill(s, data)
    s.notes_slide.notes_text_frame.text = NOTE
    prs.save(HERE / "vtmp.pptx")


if __name__ == "__main__":
    main(sys.argv[1])

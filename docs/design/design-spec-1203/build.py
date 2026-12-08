"""12/3 디자인 개선 화면설계서(전후) PDF 묶음 만들기. python build.py"""

import html
import shutil
import subprocess
import zipfile
from pathlib import Path

HERE = Path(__file__).parent
D = HERE.parent
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
W, H = 1440, 900

BEFORE_STACK = "3800 스택(worktree ui1201)"
AFTER_STACK = "3900 스택(worktree mentor1203, 브랜치 feat-mentor-all-1203)"

CSS = """
@page { size: A3 landscape; margin: 9mm; }
* { box-sizing: border-box; }
body { margin: 0; font-family: Pretendard, 'Malgun Gothic', sans-serif; color: #111827; font-size: 12.5px; line-height: 1.45; }
.page { page-break-after: always; }
.page:last-child { page-break-after: auto; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #9ca3af; padding: 5px 8px; text-align: left; vertical-align: top; }
th { background: #e5e7eb; white-space: nowrap; font-weight: 700; }
.meta th { width: 90px; } .meta td { width: auto; }
.title { font-size: 20px; font-weight: 800; }
.shots { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin: 10px 0; }
.shot { border: 1px solid #9ca3af; }
.shot h3 { margin: 0; padding: 4px 10px; font-size: 14px; border-bottom: 1px solid #9ca3af; }
.shot.b h3 { background: #f3f4f6; } .shot.a h3 { background: #1d4ed8; color: #fff; }
.frame { position: relative; }
.frame img { width: 100%; display: block; }
.rect { position: absolute; border: 2.5px solid #dc2626; border-radius: 4px; }
.shot.a .rect { border-color: #dc2626; }
.badge { position: absolute; transform: translate(-55%, -55%); width: 22px; height: 22px; border-radius: 50%;
  background: #dc2626; color: #fff; font-size: 13px; font-weight: 800; display: flex; align-items: center; justify-content: center;
  box-shadow: 0 0 0 2px #fff; }
.shot.b .badge { background: #4b5563; } .shot.b .rect { border-color: #4b5563; border-style: dashed; }
.desc td.no { width: 36px; text-align: center; font-weight: 800; }
.desc td.n { width: 36px; text-align: center; }
.desc .bn { display: inline-block; min-width: 20px; height: 20px; border-radius: 10px; color: #fff; text-align: center; font-weight: 800; font-size: 12px; line-height: 20px; }
.bn.b { background: #4b5563; } .bn.a { background: #dc2626; }
h2 { font-size: 16px; margin: 12px 0 6px; }
.note { color: #4b5563; font-size: 12px; margin: 6px 0 0; }
.phones { display: flex; gap: 18px; align-items: flex-start; flex-wrap: wrap; }
.phones figure { margin: 0; width: 230px; }
.phones img { width: 100%; border: 1px solid #9ca3af; display: block; }
.phones figcaption { font-size: 12px; margin-top: 4px; }
.tag { display: inline-block; padding: 0 7px; border-radius: 5px; font-size: 11.5px; font-weight: 700; margin-right: 4px; }
.tag.b { background: #e5e7eb; color: #374151; } .tag.a { background: #1d4ed8; color: #fff; }
ul { margin: 4px 0; padding-left: 18px; } li { margin: 2px 0; }
"""


def esc(s):
    return html.escape(s, quote=True)


def frame(img, marks, kind):
    """marks: [(번호, [(x, y, w, h), ...])] — 1440×900 기준 px."""
    parts = [f'<div class="frame"><img src="{img.as_uri()}">']
    for no, rects in marks:
        for x, y, w, h in rects:
            parts.append(
                f'<div class="rect" style="left:{x / W * 100:.3f}%;top:{y / H * 100:.3f}%;'
                f'width:{w / W * 100:.3f}%;height:{h / H * 100:.3f}%"></div>'
                f'<div class="badge" style="left:{x / W * 100:.3f}%;top:{y / H * 100:.3f}%">{no}</div>'
            )
    parts.append("</div>")
    return "".join(parts)


def meta_table(s):
    return f"""
<table class="meta">
<tr><td colspan="6" class="title">{esc(s['title'])}</td></tr>
<tr><th>화면 ID</th><td>{esc(s['id'])}</td><th>화면명</th><td>{esc(s['screen'])}</td><th>작성일</th><td>2026-12-03</td></tr>
<tr><th>근거</th><td colspan="3">{esc(s['basis'])}</td><th>해상도</th><td>웹 1440×900 · 폰 360</td></tr>
<tr><th>비교 기준</th><td colspan="5">전 = {esc(s.get('before_stack', BEFORE_STACK))} · 후 = {esc(s.get('after_stack', AFTER_STACK))}</td></tr>
</table>"""


def desc_table(s):
    rows = []
    for d in s["items"]:
        b = f'<span class="bn b">{d["b"]}</span>' if d.get("b") else "-"
        a = f'<span class="bn a">{d["a"]}</span>' if d.get("a") else "-"
        rows.append(
            f"<tr><td class='n'>{b}</td><td class='n'>{a}</td><td>{esc(d['area'])}</td>"
            f"<td>{esc(d['before'])}</td><td>{esc(d['after'])}</td><td>{esc(d['why'])}</td></tr>"
        )
    return (
        "<h2>변경 내용</h2><table class='desc'><tr><th>전</th><th>후</th><th>영역</th>"
        "<th>전 (Before)</th><th>후 (After)</th><th>근거 · 까닭</th></tr>" + "".join(rows) + "</table>"
    )


def page(s):
    out = ['<section class="page">', meta_table(s), '<div class="shots">']
    out.append(f'<div class="shot b"><h3>전 · {esc(s["before_cap"])}</h3>{frame(s["before_img"], s["before_marks"], "b")}</div>')
    out.append(f'<div class="shot a"><h3>후 · {esc(s["after_cap"])}</h3>{frame(s["after_img"], s["after_marks"], "a")}</div>')
    out.append("</div>")
    if s.get("shot_note"):
        out.append(f'<p class="note">※ {esc(s["shot_note"])}</p>')
    out.append(desc_table(s))
    out.append("</section>")
    if s.get("extra"):
        out.append('<section class="page">' + s["extra"] + "</section>")
    return "".join(out)


def phones(items):
    figs = "".join(
        f'<figure><img src="{p.as_uri()}"><figcaption><span class="tag {k}">{"전" if k == "b" else "후"}</span>{esc(c)}</figcaption></figure>'
        for k, p, c in items
    )
    return f'<div class="phones">{figs}</div>'


M = D / "mentor-all-1203" / "img"
ST = D / "status-1203" / "img"
RP = D / "right-panel-final-1203" / "shots"

SPECS = [
    {
        "file": "01_내공사_카드.pdf",
        "title": "01. 내 공사 — 카드 전체 누르기 · 업체 수 · 채팅하러 가기",
        "id": "D1203-01",
        "screen": "고객 · 내 공사 목록",
        "basis": "11/30 멘토 피드백 #6 · #8 · #9 · #10",
        "before_cap": "링크 두 개, 업체 수 없음",
        "after_cap": "카드 전체 링크, 단추 하나",
        "before_img": M / "before-w-my.png",
        "after_img": M / "after-w-my.png",
        "before_marks": [
            (1, [(1176, 92, 142, 28)]),
            (2, [(136, 372, 92, 28), (566, 372, 92, 28)]),
            (3, [(136, 206, 236, 22)]),
            (4, [(136, 170, 126, 28)]),
        ],
        "after_marks": [
            (1, [(1176, 86, 142, 28)]),
            (2, [(136, 378, 114, 48), (566, 378, 114, 48)]),
            (3, [(136, 314, 132, 22)]),
            (4, [(120, 128, 414, 312), (550, 128, 414, 312)]),
        ],
        "items": [
            {"b": 1, "a": 1, "area": "목록 머리 오른쪽", "before": "'시장견적서 새로 받기' 링크", "after": "삭제. 새 공사는 위 메뉴 '인테리어 시작'으로만", "why": "#9 할 일 단추를 '채팅하러 가기' 하나로"},
            {"b": 2, "a": 2, "area": "카드 아래 단추", "before": "'업체 고르기' 글 링크(단계마다 문구 다름)", "after": "'채팅하러 가기' 파란 단추 하나로 고정", "why": "#9 업체 고르기 · 단계 이동은 재재 채팅에서"},
            {"b": 3, "a": 3, "area": "카드 요약 줄", "before": "면적 · 실크 · 마지막 소식만, 업체 정보 없음", "after": "'업체 n곳 담음 · 견적서 n곳 · 확정 n곳' 줄(없으면 '아직 담은 업체가 없어요'). 마우스 올리면 업체별 상태. 실측 요청 뒤 맨 앞에 아파트 이름", "why": "#10 지역 대신 아파트명, 확인한 업체 수"},
            {"b": 4, "a": 4, "area": "카드 전체", "before": "제목 줄만 링크, 마우스 올려도 변화 없음", "after": "카드 전체가 재재 화면 링크 · 마우스 올리면 파란 테두리 · 같은 줄 카드 높이 같게", "why": "#6 · #8 카드 크기 같게, 카드 전체를 누를 수 있게"},
        ],
        "shot_note": "아파트 이름은 실측 요청 때 적은 값이라 실측 전인 이 공사에는 안 보임(API에 apt_name 추가).",
        "extra": "<h2>폰 360</h2>" + phones([("b", M / "before-m-my.png", "내 공사"), ("a", M / "after-m-my.png", "내 공사")])
        + "<p class='note'>폰에서도 카드 전체 누르기 · 단추 하나 · 업체 수 줄 같음. 가로 스크롤 없음, 단추 40px 이상.</p>",
    },
    {
        "file": "02_재재화면_업체단계.pdf",
        "title": "02. 재재 화면 업체 단계 — 진행 패널에서 바로 담기 · 추천 질문",
        "id": "D1203-02",
        "screen": "고객 · 공사 화면(재재 채팅 + 오른쪽 진행 패널) · 업체 고르기 단계",
        "basis": "11/30 멘토 피드백 #5 · #13",
        "before_cap": "패널은 대화 카드로 보내기만",
        "after_cap": "패널 안에서 담기, 입력칸 위 추천 질문",
        "before_img": M / "before-w-mid.png",
        "after_img": M / "after-w-mid.png",
        "before_marks": [
            (1, [(1092, 512, 318, 44)]),
            (2, [(150, 836, 708, 48)]),
        ],
        "after_marks": [
            (1, [(1092, 512, 318, 296)]),
            (2, [(1346, 552, 52, 42), (1346, 623, 52, 42), (1346, 694, 52, 42), (1346, 765, 52, 42)]),
            (3, [(1092, 830, 318, 46)]),
            (4, [(150, 790, 398, 40)]),
        ],
        "items": [
            {"b": 1, "a": 1, "area": "진행 패널 · 지금 할 일 카드", "before": "공정 줄 아래 '대화 카드에서 하기' 단추뿐", "after": "'목공 업체 담기 · 가견적 낮은 순' 4곳: 업체 이름 · 가견적 · 조건 맞춘 수 · 평점", "why": "#13 업체 고르기를 오른쪽 패널에서"},
            {"b": None, "a": 2, "area": "업체 줄 오른쪽", "before": "-", "after": "'담기' 단추(담으면 '빼기'). 공정마다 3곳까지, 위 공정 줄 ●○○ 이 같이 바뀜", "why": "#13 한 번에 끝나는 일은 패널에서 바로"},
            {"b": None, "a": 3, "area": "카드 맨 아래", "before": "-", "after": "'업체 모두 보기 · 정렬 · 필터' → 대화 카드로 이동. 정렬 · 필터 · 실측 요청은 대화 카드에서", "why": "고르기 · 비교처럼 오래 보는 일은 대화 카드에 둠(단추 중복 방지)"},
            {"b": 2, "a": 4, "area": "입력칸 위", "before": "빈 입력칸만", "after": "지금 단계에 맞는 추천 질문 칩(예: '업체는 뭘 보고 고르면 좋아요?'). 누르면 재재에게 물음, 한 번 물으면 사라짐", "why": "#5 첫 진입 때 무엇을 물을지 모름"},
        ],
        "extra": "<h2>폰 360</h2>" + phones([("b", M / "before-m-mid.png", "재재 화면"), ("a", M / "after-m-mid.png", "추천 질문(옆으로 밀기)")])
        + "<p class='note'>폰은 진행 패널이 위로 펼치는 칸, 추천 질문은 한 줄 가로 밀기.</p>",
    },
    {
        "file": "03_견적서도착_정할것.pdf",
        "title": "03. 견적서가 왔을 때 — '● 정할 것' 점 · 시장견적서와 차이 묻기",
        "id": "D1203-03",
        "screen": "고객 · 공사 화면(재재 채팅) · 실측 견적서 도착 뒤",
        "basis": "11/30 멘토 피드백 #13-1 · #13-2",
        "before_cap": "같은 공사, 견적서 오기 전 단계",
        "after_cap": "견적서 도착 뒤",
        "before_img": M / "before-w-quote.png",
        "after_img": M / "after-w-dot.png",
        "before_marks": [
            (1, [(150, 836, 708, 48)]),
        ],
        "after_marks": [
            (1, [(218, 119, 62, 20), (218, 269, 62, 20)]),
            (2, [(220, 331, 120, 44)]),
            (3, [(341, 331, 185, 44)]),
            (4, [(150, 790, 226, 40)]),
        ],
        "items": [
            {"b": None, "a": 1, "area": "재재 카드 위", "before": "정할 것과 안내 카드가 같은 모양", "after": "고객이 정해야 하는 카드 위에 주황 '● 정할 것' 점", "why": "#13-1 확정 · 미정이면 채팅에 점"},
            {"b": None, "a": 2, "area": "견적서 도착 카드", "before": "-", "after": "'견적서 비교하기' 단추", "why": "견적서 확인 → 비교로 바로 이어지게"},
            {"b": None, "a": 3, "area": "견적서 도착 카드", "before": "-", "after": "'시장견적서와 왜 다른지 묻기' 단추. 설명은 재재 답(LLM), 금액 차이는 서버 계산 값", "why": "#13-2 표준 · 실측 견적서 차이를 비서가 설명"},
            {"b": 1, "a": 4, "area": "입력칸 위 추천 질문", "before": "추천 질문 없음", "after": "맨 앞이 '실측 견적서가 시장견적서와 왜 달라요?'(단계 따라 바뀜)", "why": "#13-2 · #5"},
        ],
        "shot_note": "전 스택(3800) DB에는 견적서가 온 공사가 없어 같은 공사의 직전 단계(도배 업체 고르기)를 전 화면으로 둠. 후 화면은 3900 DB에서 업체 쪽 견적서 보내기를 돌려 찍음.",
        "extra": "<h2>보조 화면 — 같은 공사, 대화 카드 쪽</h2>"
        + f"<div class='shots'><div class='shot a'><h3>후 · 견적서 확인 카드 + 추천 질문</h3>{frame(M / 'after-w-quote2.png', [(4, [(150, 790, 226, 40)])], 'a')}</div>"
        + "<div>" + phones([("a", M / "after-m-quote.png", "폰 360 · 견적서 온 공사")]) + "</div></div>",
    },
    {
        "file": "04_업체채팅_견적서카드.pdf",
        "title": "04. 업체 채팅 — 채팅 안 견적서 카드(보기 · 확인 · 비교)",
        "id": "D1203-04",
        "screen": "고객 · 업체 채팅",
        "basis": "11/30 멘토 피드백 #11-1",
        "before_cap": "알약 글만",
        "after_cap": "견적서 카드 + 단추",
        "before_img": M / "before-w-chat.png",
        "after_img": M / "after-w-chat2.png",
        "before_marks": [
            (1, [(830, 274, 136, 30)]),
            (2, [(1086, 94, 86, 26)]),
        ],
        "after_marks": [
            (1, [(678, 275, 440, 119)]),
            (2, [(893, 340, 96, 42)]),
            (3, [(991, 340, 115, 42)]),
        ],
        "items": [
            {"b": 1, "a": 1, "area": "대화 가운데", "before": "'실측 견적서가 왔어요' 회색 알약 글", "after": "견적서 카드: PDF 표시 · '○○가 실측 견적서를 보냈어요' · 보낸 시각", "why": "#11-1 업체 채팅에서 견적서 확인"},
            {"b": 2, "a": 2, "area": "견적서 카드 단추", "before": "머리 '견적서 보기' 링크로만 이동", "after": "카드 안 '견적서 보기'", "why": "견적서가 온 자리에서 바로 열기"},
            {"b": None, "a": 3, "area": "견적서 카드 단추", "before": "-", "after": "'확인 · 비교하기'(확인 전에만). 확정 뒤에는 '견적서 보기'만", "why": "확인 → 비교 흐름을 채팅에서 끝냄"},
            {"b": None, "a": None, "area": "업체 쪽 채팅 머리", "before": "견적서 올리기는 업체 화면에서만", "after": "업체 채팅 머리에 '견적서 올리기'", "why": "#11-1 업체 채팅에서 견적서 올리기"},
        ],
        "extra": "<h2>확정 뒤 · 폰 360</h2>"
        + f"<div class='shots'><div class='shot a'><h3>후 · 업체 확정 뒤(확인 단추 없음)</h3>{frame(M / 'after-w-chat.png', [], 'a')}</div>"
        + "<div>" + phones([("a", M / "after-m-chat.png", "폰 360 · 채팅 견적서 카드")]) + "</div></div>",
    },
    {
        "file": "05_오른쪽_진행패널.pdf",
        "title": "05. 오른쪽 '진행' 패널 — 검은 상자 · 같은 말 반복 정리",
        "id": "D1203-05",
        "screen": "고객 · 공사 화면 오른쪽 패널(웹) / 위로 펼치는 칸(폰)",
        "basis": "11/20 멘토 '비서가 주, 패널은 보조' · 11/30 '공정 최대 16개 · 공정별 업체 3곳' · A~E안 비교",
        "before_stack": "12/1 시안 3800(ui1201) 처음 모양",
        "after_stack": "12/3 3800 반영 화면(fix-bugs-design-1203)",
        "before_cap": "검은 상자 + 머리 띠 + 공정 카드 3장",
        "after_cap": "끝난 단계 접기 → 지금 할 일 → 다음 → 금액 · 기간",
        "before_img": RP / "ui1201-now.png",
        "after_img": ST / "mid-w1440.png",
        "before_marks": [
            (1, [(1076, 200, 348, 96)]),
            (2, [(1208, 113, 114, 58)]),
            (3, [(114, 122, 1082, 36)]),
            (4, [(1076, 370, 348, 180)]),
            (5, [(1084, 668, 334, 74)]),
            (6, [(1076, 818, 348, 82)]),
        ],
        "after_marks": [
            (1, [(1076, 198, 348, 58)]),
            (2, [(1076, 268, 348, 300)]),
            (3, [(1092, 364, 318, 136)]),
            (4, [(1092, 512, 318, 44)]),
            (5, [(1076, 578, 348, 94)]),
            (6, [(1076, 683, 348, 62)]),
            (7, [(1076, 756, 348, 90)]),
            (8, [(114, 80, 258, 24)]),
        ],
        "items": [
            {"b": 1, "a": 2, "area": "패널 맨 위", "before": "큰 검은 '지금 할 일' 상자 — 화면에서 가장 무거워 대화보다 먼저 보임", "after": "검은 상자 삭제. 파랑 테두리 '지금 할 일' 카드 하나(위에서 늘 세 번째)", "why": "비서(대화)가 주, 패널은 보조"},
            {"b": 2, "a": None, "area": "머리 띠 오른쪽", "before": "'지금 할 일 · 업체 고르기' 단추 — 검은 상자와 같은 말", "after": "삭제", "why": "같은 말 세 번(띠 · 상자 · 대화 칩) → 한 번"},
            {"b": 3, "a": 8, "area": "머리 띠", "before": "'도배 진행 3/8' 두꺼운 8칸 막대", "after": "'공사 순서 목공 → 마루 → 도배' 한 줄. 공정별 진행은 패널 지금 카드 안에만", "why": "같은 진행을 여러 곳에서 따로 세지 않음"},
            {"b": 4, "a": 3, "area": "공정별 진행", "before": "공정마다 큰 카드 3장이 '고르는 중 3/8 · 1곳 고름'으로 똑같이 보임", "after": "지금 카드 안 공정 줄(공정당 약 45px): ●○○ 담은 칸 · 업체 이름 · '3곳 더'", "why": "공정 16개로 늘어도 단계 수는 그대로(11/30 확장성)"},
            {"b": None, "a": 4, "area": "지금 카드 단추", "before": "-", "after": "단추 하나. 한 번에 끝나는 일은 패널에서, 고르기 · 비교는 '대화 카드에서 하기'", "why": "대화 카드와 단추 중복 방지(C안 약점 보완)"},
            {"b": 5, "a": None, "area": "할 일 체크박스", "before": "패널 안 체크박스(이 기기에만 저장, 다른 기기에서 사라짐)", "after": "삭제. 재재가 대화 카드에서 묻고, 끝나면 ✓ 기록으로", "why": "서버에 없는 상태 없앰"},
            {"b": None, "a": 1, "area": "끝난 단계", "before": "-", "after": "'끝난 단계 n개' 한 줄 접기 + 펼치기", "why": "끝난 단계가 쌓여도 '지금'이 아래로 밀리지 않음(A안 약점 보완)"},
            {"b": None, "a": 5, "area": "다음 · 남은 단계", "before": "-", "after": "'다음 · 실측 날짜' 한 줄 + 남은 단계 4개 한 줄", "why": "앞뒤 흐름은 보이되 짧게"},
            {"b": 6, "a": 6, "area": "금액 · 기간", "before": "미니 공정표가 첫 화면 아래로 밀림, 금액 없음", "after": "시장견적서 금액 · 예상 공사 기간 칸 2개", "why": "처음 고객이 돈 · 날짜를 한눈에"},
            {"b": None, "a": 7, "area": "맨 아래", "before": "-", "after": "우리 집 한 줄 + 서류 보기 · 업체 모두 보기 · 결정 기록 링크", "why": "자주 찾는 정보로 가는 길"},
        ],
        "shot_note": "전 화면은 도배 단계, 후 화면은 목공 단계라 공정 · 업체 이름이 다름(모양 비교용).",
        "extra": """
<h2>검토한 안과 고른 까닭</h2>
<table>
<tr><th>안</th><th>모양</th><th>좋은 점</th><th>아쉬운 점</th><th>결과</th></tr>
<tr><td>A/B/C (업체 단계)</td><td>A 카드 채우기 · B 공정 표 + 미니 공정표 · C 할 일함</td><td>B: 16공정까지 한 줄씩, C: 패널 = 대화 카드 바로가기</td><td>A: 공정마다 큰 카드 그대로</td><td>A~E 비교로 넘어감</td></tr>
<tr><td>A 단계 타임라인(Asana식)</td><td>공사 단계 7개 세로, 지금 단계 안에 공정 줄, ✓ 줄마다 누가 · 날짜</td><td>공정이 늘어도 단계 수 같음, 재재가 한 일이 보임</td><td>끝난 단계가 쌓이면 '지금'이 밀림</td><td><b>바탕으로 채택</b></td></tr>
<tr><td>B 공정 × 단계 표</td><td>공정 줄 · 단계 칸 점 표</td><td>공정별 위치 한눈에</td><td>공정 16개면 길어짐, 할 일이 약함</td><td>점 대신 줄 글자만 가져옴</td></tr>
<tr><td>C 할 일 카드 + 지난 일</td><td>맨 위 큰 할 일 카드</td><td>해야 할 일이 가장 또렷, 길이 일정</td><td>전체 단계 약함, 대화 카드와 단추 중복</td><td>'지금 할 일 카드' 가져옴, 단추는 하나</td></tr>
<tr><td>D 공정 칩 + 공정별 타임라인</td><td>공정 칩으로 고르기</td><td>한 공정을 깊게 보기</td><td>멘토가 뺀 공정 탭과 비슷, 칩 넘침</td><td>버림</td></tr>
<tr><td>E 달력 중심</td><td>주 단위 달력, 실측 ◆ · 공사 막대</td><td>일정 · 겹침이 바로 보임</td><td>업체 단계엔 달력이 빔</td><td>날짜 단계에서만 지금 카드 안 막대로</td></tr>
</table>
<p class="note">자세한 시안: 오른쪽패널-ABC.pdf · 진행패널-Asana식-시안.pdf · 진행패널-A-E안.pdf · 진행패널-개선판.pdf (같은 zip의 참고 폴더)</p>
<h2>다른 상태 · 폰</h2>
<div class="shots"><div class="shot a"><h3>후 · 끝난 공사, 접기 펼침(공정별 날짜 막대)</h3>"""
        + frame(ST / "done-w1440-past.png", [], "a")
        + "</div><div>"
        + phones([("a", ST / "mid-m360.png", "폰 360 · 진행 패널은 위로 펼치는 칸")])
        + "</div></div>",
    },
]


def cover():
    rows = "".join(
        f"<tr><td>{esc(s['id'])}</td><td>{esc(s['file'])}</td><td>{esc(s['screen'])}</td><td>{esc(s['basis'])}</td></tr>" for s in SPECS
    )
    return f"""<section class="page">
<table class="meta"><tr><td class="title" colspan="4">12/3 디자인 개선 화면설계서(전후) — 목차</td></tr>
<tr><th>작성일</th><td>2026-12-03</td><th>대상</th><td>믿집 고객 화면(웹 1440×900 · 폰 360)</td></tr>
<tr><th>비교 기준</th><td colspan="3">전 = {BEFORE_STACK} · 후 = {AFTER_STACK}. 05번 진행 패널은 12/1 시안 → 12/3 반영 화면</td></tr></table>
<h2>파일</h2>
<table><tr><th>화면 ID</th><th>파일</th><th>화면</th><th>근거</th></tr>{rows}</table>
<h2>보는 법</h2>
<ul>
<li>각 파일 1쪽: 화면 정보 표 → 전 · 후 화면 나란히 → 변경 내용 표</li>
<li>회색 점선 번호 = 전 화면의 문제 위치, 빨간 번호 = 후 화면의 바뀐 위치. 표의 '전' · '후' 칸 번호와 짝</li>
<li>2쪽: 폰 360 화면 · 보조 화면 · 검토한 안</li>
</ul>
<h2>멘토 피드백 반영 현황(11/30 기준)</h2>
<table><tr><th>#</th><th>멘토 말</th><th>상태</th><th>파일</th></tr>
<tr><td>6 · 8</td><td>카드 크기 같게, 카드 전체 누르기</td><td>반영</td><td>01</td></tr>
<tr><td>9</td><td>'업체 고르기' · '표준견적서 새로 받기' 대신 '채팅하러 가기'</td><td>반영</td><td>01</td></tr>
<tr><td>10</td><td>지역 대신 아파트명, 확인한 업체 수</td><td>반영</td><td>01</td></tr>
<tr><td>5</td><td>첫 진입 추천 질문</td><td>반영</td><td>02 · 03</td></tr>
<tr><td>13</td><td>업체 고르기를 오른쪽 패널에서</td><td>반영</td><td>02 · 05</td></tr>
<tr><td>13-1</td><td>확정 · 미정이면 채팅에 점</td><td>반영</td><td>03</td></tr>
<tr><td>13-2</td><td>표준 · 실측 견적서 차이를 비서가 설명</td><td>반영</td><td>03</td></tr>
<tr><td>11-1</td><td>업체 채팅에서 견적서 올리기 · 확인</td><td>반영</td><td>04</td></tr>
<tr><td>22 · 23</td><td>시연 조종 화면 · 시연 데이터</td><td>따로 진행(demo-ctl-1203)</td><td>-</td></tr>
<tr><td>2</td><td>공정별 입력 칸 정의 한 곳</td><td>이번에 안 함</td><td>-</td></tr>
</table>
<p class="note">검사: 웹 tsc · oxlint · test:unit 115개 통과, 백엔드 ruff · pytest(test_v3_project_home · test_v3_contract · test_overview 30개) 통과, 폰 360 가로 스크롤 없음 · 40px 아래 단추 없음. 커밋 안 함.</p>
</section>"""


def render(name, body, out_dir):
    htm = HERE / "html" / (Path(name).stem + ".html")
    htm.parent.mkdir(exist_ok=True)
    htm.write_text(f"<!doctype html><html lang='ko'><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>", encoding="utf-8")
    pdf = out_dir / name
    subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--allow-file-access-from-files", "--no-pdf-header-footer",
         f"--print-to-pdf={pdf}", htm.as_uri()],
        check=True, capture_output=True,
    )
    return pdf


def main():
    out = HERE / "pdf"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    pdfs = [render("00_목차_반영현황.pdf", cover(), out)]
    for s in SPECS:
        pdfs.append(render(s["file"], page(s), out))
    ref = {
        "오른쪽패널-ABC.pdf": D / "right-panel-abc-1203" / "오른쪽패널-ABC.pdf",
        "오른쪽패널-레퍼런스.pdf": D / "right-panel-abc-1203" / "오른쪽패널-레퍼런스.pdf",
        "진행패널-Asana식-시안.pdf": D / "right-panel-asana-1203" / "진행패널-Asana식-시안.pdf",
        "진행패널-A-E안.pdf": D / "right-panel-asana-1203" / "진행패널-A-E안.pdf",
        "진행패널-개선판.pdf": D / "right-panel-final-1203" / "진행패널-개선판.pdf",
    }
    zp = HERE / "디자인개선-전후-화면설계서-1203.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for p in pdfs:
            z.write(p, p.name)
        for n, p in ref.items():
            z.write(p, "참고-진행패널-시안/" + n)
    print(zp, zp.stat().st_size)


if __name__ == "__main__":
    main()

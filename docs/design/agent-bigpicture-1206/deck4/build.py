"""에이전트 플로우 4차(25기 방식) 장 시안을 HTML로 만들고 PNG · PDF로 찍는다.

python build.py  →  NN.html · NN.png · agent-flow.pdf · sheet.png
"""

import subprocess
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
SEC = "05&nbsp; 에이전트 플로우&nbsp; |&nbsp; "


def page(no, crumb, title, lead, body, extra_css=""):
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><title>{no} {crumb}</title>
<link rel="stylesheet" href="../base.css"><link rel="stylesheet" href="deck.css">
<style>{extra_css}</style></head><body>
<div class="topline"></div><div class="footrule"></div><div class="crumb">{SEC}{crumb}</div><h1>{title}</h1><div class="lead">{lead}</div>
{body}
<div class="page">{no}</div></body></html>"""


def svg(lines, labels=()):
    out = ['<svg width="1920" height="1080" style="z-index:5"><defs><marker id="a" markerWidth="10" '
           'markerHeight="10" refX="9" refY="5" orient="auto"><path d="M0,1 L9,5 L0,9 z" fill="#82725F"/>'
           '</marker></defs><g stroke="#82725F" stroke-width="2" fill="none">']
    for ln in lines:
        x1, y1, x2, y2, *rest = ln
        head = "" if rest and rest[0] == "plain" else ' marker-end="url(#a)"'
        out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"{head}/>')
    out.append("</g>")
    for x, y, t in labels:
        out.append(f'<text x="{x}" y="{y}" font-size="17" fill="#625C53" font-family="Noto Sans KR">{t}</text>')
    out.append("</svg>")
    return "".join(out)


# ---------- 큰 그림 (강조 장도 같은 그림) ----------
BIG_CSS = """
.orch { position: absolute; left: 640px; top: 262px; width: 1010px; height: 500px; border: 3px solid var(--navy); background: #fff; }
.orch .head { background: var(--navy); color: #fff; height: 70px; padding: 0 26px; display: flex; align-items: center; gap: 22px; }
.orch .head b { font-size: 32px; font-weight: 800; }
.chip { font-size: 20px; font-weight: 700; padding: 6px 16px; border: 2px solid #BEB5A8; color: #EDE9E2; }
.chip.multi { background: var(--blue); border-color: var(--blue); color: #fff; }
.grp { position: absolute; left: 30px; font-size: 18px; font-weight: 700; color: var(--muted); }
.trade { position: absolute; top: 132px; width: 300px; height: 170px; border: 2px solid var(--blue); border-top-width: 8px; padding: 22px 24px; background: #fff; }
.trade b { font-size: 40px; font-weight: 800; color: var(--blue); display: block; }
.trade span { font-size: 20px; color: var(--text); margin-top: 10px; display: block; }
.common { position: absolute; top: 368px; width: 300px; height: 80px; border: 2px solid var(--line); padding: 0 24px; display: flex; align-items: center; font-size: 26px; font-weight: 800; background: #fff; }
.grow { position: absolute; left: 30px; top: 474px; width: 944px; height: 50px; border: 2px dashed var(--line); display: flex; align-items: center; padding: 0 20px; font-size: 19px; color: var(--muted); }
.grow strong { color: var(--navy); margin-right: 12px; }
"""


def big(hl=None):
    css = BIG_CSS
    if hl:
        css += f'[data-k]{{opacity:.18}} [data-k="{hl}"]{{opacity:1}}'
        if hl == "gate":
            css += ".orch{border-color:#E3DED5}"
    lines = [(300, 375, 342, 375), (595, 375, 637, 375), (470, 450, 470, 532),
             (1650, 375, 1687, 375), (1755, 450, 1755, 517)]
    return css, svg(lines) + """
<div class="box" data-k="in" style="left:100px; top:300px; width:200px; height:150px;"><b>고객 메시지</b><span>+ 보던 화면</span></div>
<div class="box" data-k="gate" style="left:345px; top:300px; width:250px; height:150px;"><b>입구 관문</b><span>규칙 + 의도 분류기</span></div>
<div class="box dash" data-k="gate" style="left:345px; top:544px; width:250px; height:112px;"><b style="font-size:23px">범위 밖 · 애매함</b><span>안내 · 되묻기</span></div>
<div class="orch">
  <div class="head" data-k="orch"><b>오케스트레이터</b><span class="chip">단일 → 바로 호출</span><span class="chip multi">복합 → 나누고 합침</span></div>
  <div class="grp" data-k="trade" style="top:98px;">공정 에이전트</div>
  <div class="trade" data-k="trade" style="left:30px;"><b>도배</b><span>조건 해석 → 생성</span></div>
  <div class="trade" data-k="trade" style="left:352px;"><b>목공</b><span>자체 검색 · 검증</span></div>
  <div class="trade" data-k="trade" style="left:674px;"><b>마루</b><span>도구 판단 루프</span></div>
  <div class="grp" data-k="common" style="top:334px;">공통 담당</div>
  <div class="common" data-k="common" style="left:30px;">가이드</div>
  <div class="common" data-k="common" style="left:352px;">견적 설명</div>
  <div class="common" data-k="common" style="left:674px;">일정</div>
</div>
<div class="box" data-k="out" style="left:1690px; top:300px; width:130px; height:150px; padding:0 10px;"><b style="font-size:21px; white-space:nowrap">출력 검사</b><span style="font-size:17px">숫자 · 개인정보</span></div>
<div class="box" data-k="out" style="left:1690px; top:529px; width:130px; height:120px; padding:0 12px;"><b>답</b><span style="font-size:17px">글 · 카드</span></div>
<div class="bar" data-k="base"><span><strong>계산 엔진</strong>금액 · 날짜</span><span><strong>지식 검색</strong>시방서 · 법령</span><span><strong>답변 카드</strong>검증한 답</span></div>
"""


# ---------- 상세 장 ----------
def gate_detail():
    row = 'style="margin-top:10px; padding:9px 12px; border:1.5px solid var(--line); font-size:19px; color:var(--text);"'
    on = 'style="margin-top:10px; padding:9px 12px; background:var(--blue); font-size:19px; color:#fff; font-weight:700;"'
    down = '<div style="text-align:center; color:var(--muted); font-size:18px; margin:4px 0;">↓</div>'
    mini = 'style="padding:9px 12px; border:1.5px solid var(--line); font-size:19px; color:var(--text);"'
    return svg([(460, 595, 517, 595), (880, 595, 937, 595), (1340, 595, 1397, 595)]) + f"""
<div class="bubble" style="left:100px; top:262px; width:1720px;"><small>예시 질문</small>“거실 몰딩 바꾸고 도배도 새로 하려는데, 뭐부터 해요?”</div>
<div class="card" style="left:100px; top:410px; width:360px; height:370px;"><div class="n">01</div><h3>받기</h3><p>고객 질문<br>+ 보던 화면</p></div>
<div class="card" style="left:520px; top:410px; width:360px; height:370px;"><div class="n">02</div><h3>가리기</h3><p>전화번호 · 동호수 가림<br>1,000자까지</p></div>
<div class="card" style="left:940px; top:410px; width:400px; height:370px;"><div class="n">03</div><h3>판단</h3>
  <div style="margin-top:12px"><div {mini}>버튼 · 이어지는 답이면 그대로</div>{down}<div {mini}>의도 분류기 0.70 이상</div>{down}<div {mini}>낮으면 키워드 · 보던 화면</div></div></div>
<div class="card" style="left:1400px; top:410px; width:420px; height:370px;"><div class="n">04</div><h3>보낼 곳</h3>
  <div {row}>범위 밖 → 정해 둔 안내</div><div {row}>애매함 → 후보 버튼 2~3개</div><div {row}>하나 → 그 담당</div>
  <div {on}>섞임 → 오케스트레이터</div><div style="margin-top:8px; font-size:17px; color:var(--blue); font-weight:700;">이 질문: 목공 + 도배</div></div>
<div class="note"><strong>LLM 켬</strong>LLM이 대화 맥락을 먼저 읽고, 못 읽으면 관문이 정함</div>
"""


def orch_detail():
    lines = [(600, 327, 757, 327), (980, 327, 1057, 327),
             (670, 605, 757, 537), (670, 605, 757, 677),
             (1000, 535, 1057, 535), (1000, 675, 1057, 675),
             (1260, 535, 1337, 535), (1260, 675, 1337, 675)]
    labels = [(612, 312, "나누지 않고 바로")]
    return svg(lines, labels) + """
<div class="lbl" style="left:100px; top:300px; font-size:24px; color:var(--navy);">단일</div>
<div class="bubble" style="left:200px; top:282px; width:400px;">“강마루 시공은 며칠 걸려요?”</div>
<div class="card blue" style="left:760px; top:272px; width:220px; height:110px; display:flex; align-items:center;"><h3>마루</h3></div>
<div class="card" style="left:1060px; top:272px; width:760px; height:110px;"><h3>답</h3><p style="margin-top:2px">담당 답을 그대로 사용</p></div>

<div style="position:absolute; left:100px; top:430px; width:1720px; border-top:2px dashed var(--line);"></div>
<div class="lbl" style="left:100px; top:585px; font-size:24px; color:var(--navy);">복합</div>
<div class="lbl" style="left:760px; top:452px;"><span class="tag">01</span> 나누기</div>
<div class="lbl" style="left:1060px; top:452px;"><span class="tag">02</span> 부르기 (최대 3)</div>
<div class="lbl" style="left:1340px; top:452px;"><span class="tag">03</span> 합치기</div>
<div class="bubble" style="left:200px; top:540px; width:470px;">“거실 몰딩 바꾸고 도배도<br>새로 하려는데, 뭐부터 해요?”</div>
<div class="card sky" style="left:760px; top:480px; width:240px; height:110px;"><h3 style="font-size:23px">목공 몫</h3><p style="margin-top:2px; font-size:18px">몰딩 바꾸기</p></div>
<div class="card sky" style="left:760px; top:620px; width:240px; height:110px;"><h3 style="font-size:23px">도배 몫</h3><p style="margin-top:2px; font-size:18px">도배 새로 하기</p></div>
<div class="card blue" style="left:1060px; top:480px; width:200px; height:110px;"><h3>목공</h3></div>
<div class="card blue" style="left:1060px; top:620px; width:200px; height:110px;"><h3>도배</h3></div>
<div class="card navy" style="left:1340px; top:480px; width:480px; height:250px;"><div class="n">공정 순서로 이어 붙임</div>
  <p style="color:#fff; font-size:21px; margin-top:14px; line-height:1.7">[목공] 몰딩 길이 · 걸레받이 확인<br>[도배] 기존 벽지 철거 여부 확인<br><b style="color:#BEB5A8">순서</b> 목공이 끝난 뒤 도배</p></div>
<div class="note"><strong>원칙</strong>LLM 호출 없음 · 담당 답을 다시 쓰지 않음</div>
"""


def grid(cols, rows, top=270, height=None, cls="grid lg"):
    cells = []
    for r in rows:
        cells.extend(r)
    style = f"left:100px; top:{top}px; width:1720px; grid-template-columns:{cols};"
    return f'<div class="{cls}" style="{style}">' + "".join(cells) + "</div>"


def c(text, cls=""):
    return f'<div class="{cls}">{text}</div>'


def trade_diff():
    rows = [
        [c(""), c("도배", "h"), c("목공", "h"), c("마루", "h")],
        [c("검색 (RAG)", "rh"), c("키워드 + 의미 검색"), c("전용 색인 + 임베딩"), c("바닥 검색 + 답변 카드")],
        [c("답 만들기", "rh"), c("조건 확인 → 생성"), c("생성 → 별도 검증"), c("도구 판단 루프")],
        [c("지침", "rh"), c("해석 · 생성"), c("작성 · 검증 · 조건"), c("바닥 + 공통 루프")],
    ]
    return grid("230px repeat(3, 1fr)", rows) + """
<div class="note"><strong>같은 틀</strong>공종 폴더 하나 = 에이전트 하나</div>
"""


def trade_branch():
    lines = [(320, 505, 377, 505), (640, 505, 697, 505),
             (960, 505, 1057, 385), (960, 505, 1057, 565), (960, 505, 1057, 745),
             (1440, 310, 1440, 276, "plain"), (1440, 276, 210, 276, "plain"), (210, 276, 210, 437)]
    labels = [(1100, 268, "고객이 답하면 같은 담당이 이어서")]
    return svg(lines, labels) + """
<div class="card" style="left:100px; top:440px; width:220px; height:130px;"><h3>질문</h3><p style="font-size:18px">+ 이전 대화</p></div>
<div class="card" style="left:380px; top:440px; width:260px; height:130px;"><h3>조건 해석</h3><p style="font-size:18px">요청 · 시공 조건 · 정정</p></div>
<div class="card" style="left:700px; top:440px; width:260px; height:130px;"><h3>근거 조회</h3><p style="font-size:18px">공종 자료 · 계산 결과</p></div>
<div class="card sky" style="left:1060px; top:312px; width:760px; height:140px;"><h3>조건 부족 → 되묻기</h3><p>시공 조건 중 빈 것만 물음</p></div>
<div class="card blue" style="left:1060px; top:492px; width:760px; height:140px;"><h3>조건 · 근거 있음 → 답</h3><p>찾은 근거로 답 작성</p></div>
<div class="card" style="left:1060px; top:672px; width:760px; height:140px;"><h3>근거 부족 → 현장 확인</h3><p>단정하지 않고 실측 때 볼 것 안내</p></div>
<div class="note"><strong>마지막</strong>근거 없는 숫자 · 위험한 표현은 출력 검사에서 뺌</div>
"""


def common_detail():
    rows = [
        [c(""), c("가이드", "h dark"), c("견적 설명", "h dark"), c("일정", "h dark")],
        [c("읽는 것", "rh"), c("공통 카드 · 시장견적서"), c("견적서 줄 · 가견적 차이"), c("공정표 · 실측 일정 초안")],
        [c("답 모양", "rh"), c("카드 + 다음 할 일"), c("풀이 + 계산 상자"), c("초안 카드 + 요청 버튼")],
        [c("안 하는 것", "rh"), c("숫자 만들기"), c("금액 만들기"), c("날짜 만들기 · 확정")],
    ]
    return grid("230px repeat(3, 1fr)", rows) + """
<div class="note"><strong>원칙</strong>숫자는 계산 엔진, 보내기 · 확정은 고객</div>
"""


def real():
    return """
<div class="shot" style="left:100px; top:262px; width:840px;"><b>공정 에이전트 (마루)</b><span>“강마루 시공은 며칠 걸려요?”</span><img src="real-floor.png"></div>
<div class="shot" style="left:980px; top:262px; width:840px;"><b>견적 설명</b><span>“실측 견적서가 시장견적서와 왜 달라요?”</span><img src="real-quote.png"></div>
<div class="src" style="top:900px; font-size:19px; color:var(--text);">답 글의 숫자는 계산 결과 · 근거 원문 · 고객 글에 있는 것만 남김 &nbsp;·&nbsp; 화면: 믿집 시연 화면 (2026.12.04 예시 데이터)</div>
"""


RAT_CSS = """
.card { gap: 0; }
.big-n { font-size: 64px; font-weight: 800; color: var(--navy); letter-spacing: -1px; line-height: 1.1; }
.what { font-size: 21px !important; color: var(--text); margin-top: 12px !important; line-height: 1.45; }
.who { font-size: 16px !important; color: var(--muted) !important; margin-top: 14px !important; font-weight: 700; }
.card.blue h3 { font-size: 28px; }
"""


def rationale():
    lines = [(372, 556, 372, 597), (959, 556, 959, 597), (1547, 556, 1547, 597)]
    def top(num, what, src):
        return (f'<div class="big-n">{num}</div><p class="what">{what}</p><p class="who">{src}</p>')
    def bottom(title, body):
        return f'<h3>{title}</h3><p>{body}</p>'
    return svg(lines) + f"""
<div class="lbl" style="left:100px; top:258px;">연구에서 본 것</div>
<div class="card" style="left:100px; top:288px; width:545px; height:268px;">{top("약 15배", "멀티 에이전트는 채팅보다 토큰을 약 15배 씀", "Anthropic (2025)")}</div>
<div class="card" style="left:687px; top:288px; width:545px; height:268px;">{top("최대 −70%", "순서대로 풀어야 하는 과제에서 다중 구조 성능이 39~70% 떨어짐", "Kim et al. · Google Research (2025)")}</div>
<div class="card" style="left:1275px; top:288px; width:545px; height:268px;">{top("약 +50%", "감독자가 하위 답을 다시 쓰지 않고 그대로 넘기자 성능이 오름", "LangChain (2025)")}</div>
<div class="lbl" style="left:100px; top:576px; color:var(--blue);">믿집 설계</div>
<div class="card blue" style="left:100px; top:606px; width:545px; height:200px;">{bottom("단일 질문은 바로 담당에게", "나누기 · 합치기를 건너뜀<br>오케스트레이터 LLM 호출 0")}</div>
<div class="card blue" style="left:687px; top:606px; width:545px; height:200px;">{bottom("되물은 담당이 이어서", "상담은 주고받는 순차 대화<br>한 담당이 다음 답까지 맡음")}</div>
<div class="card blue" style="left:1275px; top:606px; width:545px; height:200px;">{bottom("합칠 때 다시 쓰지 않음", "담당 답을 공정 순서로 이어 붙임<br>담당이 확인한 조건이 빠지지 않음")}</div>
<div class="note"><strong>확인</strong>한 공종 질문을 잘못 나눈 경우 0/10 · 공정 순서 위반 0 &nbsp;<span style="color:var(--muted); font-size:17px">(E4 평가, 2026.11.19)</span></div>
<div class="src">Anthropic, How we built our multi-agent research system · Kim et al., Towards a Science of Scaling Agent Systems (arXiv 2512.08296) · LangChain, Benchmarking Multi-Agent Architectures</div>
"""


def expansion():
    lines = [(495, 495, 537, 495), (935, 495, 977, 495), (1375, 495, 1417, 495)]
    return svg(lines) + """
<div class="card blue" style="left:100px; top:330px; width:395px; height:330px;"><div class="n">지금</div><h3>도배 · 목공 · 마루</h3><p>시연 3공종<br>전용 에이전트</p></div>
<div class="card" style="left:540px; top:330px; width:395px; height:330px;"><div class="n">준비됨</div><h3>타일 · 욕실</h3><p>공종 폴더 있음<br>욕실은 타일로 넘김</p></div>
<div class="card" style="left:980px; top:330px; width:395px; height:330px;"><div class="n">지식 카드로 답하는 중</div><h3>나머지 공종</h3><p>주방 · 도장 · 필름 · 전기<br>창호 · 철거 · 설비</p></div>
<div class="card navy" style="left:1420px; top:330px; width:400px; height:330px;"><div class="n">목표</div><h3>인테리어 전반</h3><p>오케스트레이터가<br>모든 공정 에이전트를 관장</p></div>
<div class="note"><strong>추가 방법</strong>템플릿 폴더 복사 → 맡는 질문(spec) · 자료 찾기(retrieval) · 답 지침(prompt) 채우기</div>
"""



# ---------- 담당자 장 ----------
def member(owner, example, steps, changes):
    xs = [100, 542, 984, 1426]
    lines = [(x + 395, 475, x + 439, 475) for x in xs[:3]]
    body = svg(lines)
    body += f'<div class="bubble" style="left:100px; top:262px; width:1720px; padding:14px 22px;"><small>예시 질문</small>{example}</div>'
    for i, (x, (h, p_)) in enumerate(zip(xs, steps), 1):
        body += f'<div class="step" style="left:{x}px;"><div class="n">0{i}</div><h3>{h}</h3><p>{p_}</p></div>'
    body += '<div class="lbl" style="left:100px; top:618px; font-size:22px; color:var(--navy);">개편 &nbsp;<span style="font-weight:500; color:var(--muted)">전 → 후</span></div><div class="chg">'
    for bf, af, rf in changes:
        body += f'<div class="bf">{bf}</div><div class="ar">→</div><div class="af">{af}</div><div class="rf">{rf}</div>'
    return body + "</div>"


def m_gate():
    return member("형준", "“거실 몰딩 바꾸고 도배도 새로 하려는데, 뭐부터 해요?”",
        [("가리기", "전화번호 · 동호수 가림<br>1,000자까지"),
         ("규칙", "버튼 · 이어지는 답<br>12공종 낱말"),
         ("의도 분류기", "문자 TF-IDF + 로지스틱 회귀<br>0.70 이상만 사용"),
         ("보낼 곳", "범위 밖 · 되묻기<br>담당 · 오케스트레이터")],
        [("공종 질문도 '범위 밖' 안내로 끝남", "12공종 낱말이 있으면 공종으로 · 정확도 0.836 → 0.940", "E1 평가"),
         ("답이 길고 결론이 뒤에", "결론 한 줄 · 이 집 견적서 카드 · 업체에 요청할 말", "11/23"),
         ("지어낸 기간 · 금액 숫자", "출력 검사: 계산 엔진 값만, 단위 · 전각 숫자까지", "11/23")])


def m_dobae():
    return member("이현준", "“안방 벽에 곰팡이가 있는데 도배만 새로 하면 돼요?”",
        [("질문 해석", "요청 공사 · 배경 · 제외 조건을 나눠 읽음"),
         ("검색", "해석 결과로 키워드 + 의미 검색"),
         ("조건부 답", "근거가 조건에 맞을 때만 생성"),
         ("부족하면 확인", "되묻기 · 현장 확인 안내<br>후속 질문 이어 받기")],
        [("질문 낱말만 보고 검색", "질문 전체를 해석해 검색 · 답에 같이 씀", "#258"),
         ("관찰 사실과 원인 추정이 섞임", "본 것과 원인 점검 항목을 나눠 답함", "#273"),
         ("근거가 약해도 답함", "근거 부족이면 확인 안내 · 검색 · 토큰 · 비용 계측", "#317")])


def m_mokgong():
    return member("진환", "“문틀이랑 문선은 뭐가 달라요?”",
        [("질문 계획", "원질문 보존<br>주제 · 위험 · 복합 분리"),
         ("근거 검색", "승인 자료만 · 키워드 + 임베딩"),
         ("답 생성", "문장마다 근거 · 출처"),
         ("독립 검증", "근거 부족이면 보류<br>구조 질문은 현장 확인")],
        [("공통 상담 흐름만 씀", "목공 전용 하위 상담 연결 (단일 · 복합 모두)", "#279"),
         ("근거 없는 자재 사양도 답함", "승인 근거가 부족하면 답을 보류", "#279"),
         ("모델 호출 한 단계 약 32초", "목공 호출 20초 제한 · 복합 15.2초 · 단일 7.7초", "#307 · #308")])


def m_floor():
    return member("성민", "“강마루 시공은 며칠 걸려요?”",
        [("판단 루프", "LLM이 도구를 고름<br>검색 · 공사 정보 · 금액 · 되묻기"),
         ("코드가 실행", "금액 · 기간은 계산 엔진 값만"),
         ("답 쓰기", "물은 것의 답을 첫 문장에"),
         ("뜻 검사", "작은 모델이 문장마다 근거 판정<br>걸리면 고쳐 쓰기 · 빼기")],
        [("바닥은 공종 표 설정 한 줄", "바닥 · 타일 전용 담당 + 판단 루프 (도구 4번 · 45초)", "#245 · #274"),
         ("바닥재 금액 기준 없음", "강마루 · 장판 참고 금액 (실견적 235건 중앙값)", "#274"),
         ("짧은 답 · 지난 대화를 놓침", "입구를 문맥 해석으로 · 위험한 말은 안전 글 먼저", "#310")])


# ---------- 처리 흐름 ----------
def flow():
    def k(t, cls=""):
        return f'<span class="k {cls}">{t}</span>'
    to = '<span class="to">→</span>'
    bands = [
        ("", "입력", [k("가림 · 1,000자"), k("되물음 상태"), k("버튼")]),
        ("01", "의도 분류", [k("LLM 켬: 문맥 해석", "on"), k("기본: 규칙 + 분류기 0.70"), k("애매하면 되묻기")]),
        ("02", "배정", [k("단일 → 담당 바로", "on"), k("복합 → 나누기 · 최대 3")]),
        ("03", "공종 상담", [k("조건 해석"), to, k("근거 조회"), to, k("조건 점검")]),
        ("04", "답변 갈래", [k("조건 부족 → 되묻기"), k("근거 있음 → 답", "on"), k("근거 부족 → 현장 확인")]),
        ("05", "최종 응답", [k("공정 순서로 합침"), to, k("출력 검사"), to, k("글 · 카드 · 버튼", "dk")]),
        ("", "다음 대화", [k("되물은 담당 · 항목 저장"), to, k("답하면 같은 담당이 이어서")]),
    ]
    out = ""
    for i, (n, name, ks) in enumerate(bands):
        y = 262 + i * 92
        em = f"<em>{n}</em>" if n else ""
        out += f'<div class="band" style="top:{y}px;"><div class="bl">{em}{name}</div><div class="bc">{"".join(ks)}</div></div>'
    return out


# ---------- 부록 ----------
def appendix_cover():
    return """<div class="divp">부록</div>
<div class="divl">A. 중간 발표 뒤 바뀐 구조<br>B. 트러블슈팅 ① 관문 오분류 · ② 동시 요청 · ③ 응답 지연 · ④ 정규식 지연</div>"""


def midterm():
    lines = [(940, 560, 980, 560)]
    return svg(lines) + """
<div class="card" style="left:100px; top:280px; width:820px; height:560px; background:#EFEDE8;"><div class="n" style="color:var(--muted)">중간 발표 (11/6)</div>
  <h3>모든 질문이 오케스트레이터로</h3>
  <p style="margin-top:28px">고객 → <b>오케스트레이터</b> → 공종별 에이전트</p>
  <p>목공 · 도배 서브 에이전트 2개</p>
  <p>LLM이 정해진 형식으로 답 작성</p>
  <p>형식 · 숫자 검사</p></div>
<div class="card blue" style="left:1000px; top:280px; width:820px; height:560px;"><div class="n">지금</div>
  <h3>관문이 정하고, 복합만 오케스트레이터</h3>
  <p style="margin-top:28px">고객 → <b>관문</b> → 단일은 담당 바로</p>
  <p>공정 에이전트 3 (도배 · 목공 · 마루) + 공통 담당 3</p>
  <p>담당이 규칙 · 근거로 답, LLM은 켤 때만</p>
  <p>+ 작은 모델이 문장마다 근거 판정</p></div>
"""


def trouble(owner, cols, src):
    xs = [100, 542, 984, 1426]
    lines = [(x + 395, 540, x + 439, 540) for x in xs[:3]]
    names = ["문제", "원인", "해결", "결과"]
    out = svg(lines)
    for i, (x, nm, (h, body)) in enumerate(zip(xs, names, cols)):
        cls = "ts res" if i == 3 else ("ts fix" if i == 2 else "ts")
        inner = f'<div class="big">{h}</div><p>{body}</p>' if i == 3 else f'<h3>{h}</h3><p>{body}</p>'
        out += f'<div class="{cls}" style="left:{x}px;"><div class="n">{nm}</div>{inner}</div>'
    return out + f'<div class="src" style="top:812px; font-size:19px;">{src}</div>'


def ts_gate():
    return trouble("형준", [
        ("공종 질문이 '범위 밖' 안내로 끝남", "“도배 새로 하려면요?” 같은 질문에 정해 둔 범위 밖 글만 나감"),
        ("분류기가 일상어 위주로 판단", "다른 공종 질문 7/7이 범위 밖으로 분류됨"),
        ("공종 낱말이 있으면 범위 밖으로 끝내지 않음", "12공종 낱말을 관문 규칙으로 먼저 보고, 담당 고르기 낱말도 범위 안으로"),
        ("0.836 → 0.940", "v3 라벨 정확도 (E1 관문 평가)")],
        "근거: docs/v3/adr/agent-01-structure.md · E1 관문 평가 (2026.11.18)")


def ts_lock():
    return trouble("성민 · 형준", [
        ("같은 요청이 동시에 두 번 오면 오류", "같은 대화에 질문 두 번 · 같은 공사를 두 창에서 열기"),
        ("같은 행을 동시에 저장", "버전 충돌이 나면 세션 전체가 되돌아가 목록 조회까지 500"),
        ("잠금 · 부분 되돌리기", "같은 대화는 Redis 잠금 90초, 두 번째 요청은 409 '처리 중'<br>견적 저장만 savepoint로 되돌리기"),
        ("500 없음", "두 번째 요청은 409 '처리 중', 내 공사 목록은 200 (테스트로 확인)")],
        "근거: PR #310 (대화 잠금) · PR #262 (같은 공사 동시 열기)")


def ts_slow():
    return trouble("진환 · 성민", [
        ("목공 상담 답이 늦음", "모델 호출 한 단계가 약 32초"),
        ("호출마다 기본 30초 + 재시도", "한 턴 안에 여러 번 부르면 지연이 쌓임"),
        ("호출 제한 · 턴 마감", "목공 해석 · 생성 · 검증 호출 20초 제한<br>한 턴 45초 마감, 넘으면 규칙 흐름 답"),
        ("15.2초 · 7.7초", "실제 OpenAI 복합 상담 · 단일 목공 상담 (출처 표시 유지)")],
        "근거: 이슈 #307 · PR #308 (목공 20초) · PR #310 (한 턴 45초)")


def ts_regex():
    return trouble("이현준 · 진환", [
        ("CodeQL이 정규식 지연 위험을 지적", "도배 조건 판정에 쓰는 공백 정규식"),
        ("길이 제한 없는 반복이 겹침", "긴 입력에서 역추적이 폭증할 수 있음"),
        ("반복 길이를 유한하게 제한", "도배 질문 해석 정규식도 역추적 제한"),
        ("판정은 그대로", "증상 · 부정 · 천장 제외 · 한쪽 벽 판정 유지")],
        "근거: 이슈 #315 · PR #316 · 도배 질문 해석 정규식 역추적 제한 (12/4)")


# ---------- 그림 위주 상세 장 (12/7) ----------
def mini(hl):
    """오른쪽 위 위치 지도: 큰 그림을 줄여 지금 보는 칸만 칠함."""
    def b(x, y, w, h, t, on):
        return f'<div class="mm{" on" if on else ""}" style="left:{x}px; top:{y}px; width:{w}px; height:{h}px;">{t}</div>'
    out = b(1476, 82, 64, 60, "관문", hl == "gate")
    out += '<div style="position:absolute; left:1540px; top:111px; width:16px; height:2px; background:#82725F"></div>'
    out += '<div class="mmf"></div>'
    out += b(1556, 46, 264, 26, "오케스트레이터", hl == "orch")
    for i, (t, k) in enumerate([("도배", "dobae"), ("목공", "mok"), ("마루", "floor")]):
        out += b(1566 + i * 84, 80, 76, 40, t, hl in ("trade", k))
    for i, t in enumerate(["가이드", "견적", "일정"]):
        out += b(1566 + i * 84, 128, 76, 40, t, hl == "common")
    return out


def detail(hl, left, chip, steps, bottom, changes, src):
    """25기 상세 장 모양: 왼쪽 질문 카드 → 담당 칸(단계 카드) → 아래 답 카드, 맨 아래 개편 전후."""
    lines = []
    body = ""
    y = 282
    for i, (n, title, inner, h) in enumerate(left):
        body += f'<div class="qc" style="left:100px; top:{y}px; width:310px; height:{h}px;"><h3><span class="num">{n}</span>{title}</h3>{inner}</div>'
        if i < len(left) - 1:
            lines.append((255, y + h, 255, y + h + 37))
        last_mid = y + h / 2
        y += h + 40
    lines.append((410, int(last_mid), 457, int(last_mid)))
    body += '<div class="panel" style="left:460px; top:300px; width:1360px; height:520px;"></div>'
    body += f'<div class="pchip" style="left:490px; top:280px;">{chip}</div>'
    k = len(steps)
    gap = 44
    w = (1300 - gap * (k - 1)) / k
    for i, (n, title, inner, on) in enumerate(steps):
        x = 490 + i * (w + gap)
        body += f'<div class="st{" on" if on else ""}" style="left:{x:.0f}px; top:345px; width:{w:.0f}px; height:215px;"><h3><span class="num">{n}</span>{title}</h3>{inner}</div>'
        if i < k - 1:
            lines.append((int(x + w), 452, int(x + w + gap - 3), 452))
    lines.append((1140, 560, 1140, 597))
    n, title, inner, foot = bottom
    body += f'<div class="ans" style="left:490px; top:600px; width:1300px; height:195px;"><h3><span class="num">{n}</span>{title}</h3><div class="ft">{foot}</div>{inner}</div>'
    body += '<div class="chgs"><div class="lab">개편</div>'
    for bf, af in changes:
        body += f'<div><div class="b">전 · {bf}</div><div class="a">{af}</div></div>'
    body += "</div>"
    return svg(lines) + mini(hl) + body + f'<div class="src">{src}</div>'


def P(*xs):
    return "".join(f"<p>· {x}</p>" for x in xs)


def route(text):
    return ("02", "관문 → 담당", f"<p>{text}</p><p style='color:var(--muted); font-size:17px'>한 공종 질문이라 나누지 않음</p>", 170)


def d_gate():
    q = ("01", "고객 질문",
         '<div class="q">“거실 몰딩 바꾸고 도배도 새로 하려는데, 뭐부터 해요?”</div><p>+ 지금 보던 화면</p>'
         '<div class="hint">LLM을 켜면 대화 맥락을 먼저 읽고, 못 읽으면 이 관문이 정함</div>', 460)
    steps = [("02", "가리기", P("전화번호 · 동호수 가림", "1,000자까지 자름"), False),
             ("03", "규칙", P("버튼 · 이어지는 답이면 그대로", "12공종 낱말이 있으면 공종으로"), True),
             ("04", "의도 분류기", P("문자 TF-IDF + 로지스틱 회귀", "신뢰도 0.70 이상만 사용", "LLM 호출 없음"), False)]
    bottom = ("05", "보낼 곳",
              '<div class="pills"><div>범위 밖 → 정해 둔 안내</div><div>애매함 → 후보 버튼 2~3개</div>'
              '<div>하나 → 그 담당 바로</div><div class="on">섞임 → 오케스트레이터</div></div>'
              '<p style="margin-top:14px; font-size:20px; color:var(--blue); font-weight:700">이 질문: 목공 + 도배가 섞임 → 오케스트레이터</p>', "")
    changes = [("공종 질문도 '범위 밖' 안내로 끝남", "12공종 낱말 먼저 · 정확도 0.836 → 0.940"),
               ("답이 길고 결론이 뒤에", "결론 한 줄 + 이 집 견적서 카드"),
               ("지어낸 기간 · 금액 숫자", "출력 검사: 계산 엔진 값만 남김")]
    return detail("gate", [q], "입구 관문", steps, bottom, changes,
                  "정확도: E1 관문 평가, v3 라벨 기준 (2026.11.18)")


def d_dobae():
    left = [("01", "고객 질문", '<div class="q">“업체가 기존 벽지를 안 뜯고 초배도 없이 바로 바르던데 이래도 되나요?”</div>', 250),
            route("도배 하나 → 도배 에이전트 바로")]
    steps = [("03", "질문 해석", P("요청 공사 · 배경 · 제외 조건을 나눠 읽음", "이 질문: 덧방 · 초배 생략"), False),
             ("04", "검색", P("해석 결과로 키워드 + 의미 검색", "시방서 · 안내서에서 근거 찾기"), False),
             ("05", "조건부 답", P("근거가 조건에 맞을 때만 답", "부족하면 되묻기 · 현장 확인"), True)]
    bottom = ("06", "답 (조건을 나눠서)",
              '<div class="say">기존 벽지가 합지라면 뜯지 않고 덧방할 수 있고, 기존 벽지가 초배 역할을 하므로 별도 초배가 필요 없어요. '
              '다만 무늬나 색이 강한 벽지, 실크 등 코팅된 벽지, PVC 코팅 발포 벽지는 반드시 뜯어내야 해요.</div>',
              "실제 답 · 근거 2건 · 3문장 중 2문장")
    changes = [("질문 낱말만 보고 검색", "질문 전체를 해석해 검색 (#258)"),
               ("본 것과 원인 추정이 섞임", "본 것 · 원인 점검을 나눠 답함 (#273)"),
               ("근거가 약해도 답함", "근거 부족이면 확인 안내 (#317)")]
    return detail("dobae", left, "도배 에이전트", steps, bottom, changes,
                  "답: OpenAI 실제 호출 기록 (2026.11.20 평가, evaluation/v3/llm_live)")


def d_mok():
    left = [("01", "고객 질문", '<div class="q">“걸레받이 높이는 보통 어느 정도로 해요?”</div>', 250),
            route("목공 하나 → 목공 에이전트 바로")]
    steps = [("03", "질문 계획", P("원질문 그대로 보존", "주제 · 위험 · 복합 나눔"), False),
             ("04", "근거 검색", P("승인한 자료만", "키워드 + 임베딩"), False),
             ("05", "답 생성", P("문장마다 근거 · 출처"), False),
             ("06", "독립 검증", P("근거 부족이면 보류", "구조 질문은 현장 확인"), True)]
    bottom = ("07", "답 (출처가 있는 한 문장)",
              '<div class="say">표준품셈에서 기준으로 삼는 걸레받이 높이는 75~120㎜예요.</div>'
              '<p style="margin-top:12px; font-size:18px; color:var(--muted)">숫자는 근거 원문에 있는 것만 남김 · 없으면 답을 보류하고 현장 확인 안내</p>',
              "실제 답 · 표준품셈 근거")
    changes = [("공통 상담 흐름만 씀", "목공 전용 상담 연결, 단일 · 복합 모두 (#279)"),
               ("근거 없는 자재 사양도 답함", "승인 근거가 부족하면 답을 보류 (#279)"),
               ("호출 한 단계 약 32초", "20초 제한 · 복합 15.2초 · 단일 7.7초 (#308)")]
    return detail("mok", left, "목공 에이전트", steps, bottom, changes,
                  "답: OpenAI 실제 호출 기록 (2026.11.20 평가, evaluation/v3/llm_live) · 시간: 이슈 #307 실측")


def d_floor():
    left = [("01", "고객 질문", '<div class="q">“강마루 시공은 며칠 걸려요?”</div>', 250),
            route("마루 하나 → 마루 · 타일 에이전트 바로")]
    vd = ('<div class="vd"><div>근거 있음 · 남김</div><div>사실 아닌 안내 · 남김</div>'
          '<div class="x">근거 없음 · 뺌</div><div class="x">위험한 말 · 뺌</div></div>')
    steps = [("03", "도구 고르기 (LLM)", P("검색 · 공사 정보 · 금액 · 되묻기", "LLM은 고르기만 함"), False),
             ("04", "실행 (코드)", P("금액 · 기간은 계산 엔진 값만", "도구 4차례 · 한 턴 45초"), False),
             ("05", "근거 검사 (작은 모델)", "<p>문장마다 판정, 걸리면 한 번 고쳐 쓰기</p>" + vd, True)]
    bottom = ("06", "답 (글은 에이전트, 금액은 계산 상자)",
              '<div class="say"><b>강마루 시공 기간은 집을 본 뒤 업체가 정해요.</b> 믿집은 아직 바닥 공사 기간을 계산하지 않아요. '
              '바닥 업체에 철거 여부와 작업 범위를 확인받고, 시공에 며칠이 걸리는지 물어보세요.</div>'
              '<div class="calc"><b>믿집 계산</b>23평 × 120,000원 = 2,760,000원 · 강마루 (자재 + 시공) …</div>',
              "실제 화면 · 4문장 중 3문장")
    changes = [("바닥은 공종 표 설정 한 줄", "바닥 · 타일 전용 담당 + 판단 루프 (#245 · #274)"),
               ("바닥재 금액 기준 없음", "강마루 · 장판 참고 금액, 실견적 235건 중앙값 (#274)"),
               ("짧은 답 · 지난 대화를 놓침", "입구를 문맥 해석으로 · 위험한 말은 안전 글 먼저 (#310)")]
    return detail("floor", left, "마루 · 타일 에이전트", steps, bottom, changes,
                  "답: 믿집 시연 화면 (2026.12.04 예시 데이터) · 상한: 도구 4차례 · LLM 6번 · 한 턴 45초")


def columns(cols, note, step=100, bh=64):
    """공종 · 공통 담당을 세로 흐름 세 칸으로."""
    xs = [100, 687, 1275]
    out, lines = "", []
    for x, (name, rag, flow, guide) in zip(xs, cols):
        out += f'<div class="col" style="left:{x}px;"><div class="nm">{name}</div><div class="rg">{rag}</div><div class="gd">{guide}</div></div>'
        ys = [400 + i * step for i in range(len(flow))]
        for i, (y, (t, sm, cls, loop)) in enumerate(zip(ys, flow)):
            w = 400 if loop else 485
            out += f'<div class="fb {cls}" style="left:{x + 30}px; top:{y}px; width:{w}px; height:{bh}px;">{t}<small>{sm}</small></div>'
            if i < len(flow) - 1:
                lines.append((x + 30 + 200, y + bh, x + 30 + 200, y + step - 3))
            if loop == "back":  # 실행 → 도구 고르기로 되돌아가는 선
                rx = x + 30 + 400
                lines += [(rx, y + 32, rx + 40, y + 32, "plain"), (rx + 40, y + 32, rx + 40, y - 68, "plain"),
                          (rx + 40, y - 68, rx + 3, y - 68)]
    return svg(lines) + out + f'<div class="note" style="top:872px"><strong>같은 틀</strong>{note}</div>'


def trade_cols():
    cols = [("도배", "검색<b>키워드 + 의미 검색</b>",
             [("질문 해석", "요청 · 조건", "", None), ("검색", "해석 결과로", "", None),
              ("조건 맞으면 답", "근거가 맞을 때만", "on", None), ("부족하면 확인", "되묻기 · 현장", "", None)],
             "지침: 해석 · 생성"),
            ("목공", "검색<b>전용 색인 + 임베딩</b>",
             [("질문 계획", "원질문 보존", "", None), ("승인 자료 검색", "", "", None),
              ("답 생성", "문장마다 근거", "", None), ("독립 검증", "부족하면 보류", "on", None)],
             "지침: 작성 · 검증 · 조건"),
            ("마루 · 타일", "검색<b>바닥 검색 + 답변 카드</b>",
             [("도구 고르기", "LLM", "on", "y"), ("실행", "코드 · 최대 4차례", "on", "back"),
              ("답 쓰기", "물은 것을 첫 문장에", "", None), ("근거 검사", "작은 모델, 문장마다", "", None)],
             "지침: 바닥 + 공통 루프")]
    return mini("trade") + columns(cols, "공종 폴더 하나 = 에이전트 하나 · 금액 · 날짜는 모두 계산 엔진 값")


def common_cols():
    cols = [("가이드", "다음 할 일 안내",
             [("읽는 것", "공통 카드 · 시장견적서", "", None), ("답 모양", "카드 + 다음 할 일", "on", None),
              ("안 하는 것", "숫자 만들기", "x", None)], ""),
            ("견적 설명", "견적서가 왜 다른지",
             [("읽는 것", "견적서 줄 · 가견적 차이", "", None), ("답 모양", "풀이 + 계산 상자", "on", None),
              ("안 하는 것", "금액 만들기", "x", None)], "“실측 견적서가 시장견적서와 왜 달라요?”"),
            ("일정", "공정표 · 실측 일정",
             [("읽는 것", "공정표 · 실측 일정 초안", "", None), ("답 모양", "초안 카드 + 요청 버튼", "on", None),
              ("안 하는 것", "날짜 만들기 · 확정", "x", None)], "")]
    return mini("common") + columns(cols, "숫자는 계산 엔진, 보내기 · 확정은 고객이 누름", step=140, bh=90)


def orch_pic():
    return mini("orch") + orch_detail()



# ---------- 4차: 25기 방식 (12/7) ----------
# 큰 그림은 이름만, 담당 장 앞에 '위치 장'(큰 그림에서 그 칸만 금색 테두리),
# 상세 장은 질문 → 담당 칸 → 실제 답. 개편 전후 줄 · 실험 숫자 · 출처 줄은 장에서 빼고 노트로.
HL = "#C9962B"

BIG4_CSS = """
.o4 { position: absolute; left: 640px; top: 262px; width: 1010px; height: 450px; border: 3px solid var(--navy); background: #fff; }
.o4 .head { background: var(--navy); color: #fff; height: 70px; padding: 0 28px; display: flex; align-items: center; font-size: 32px; font-weight: 800; }
.o4 .grp { position: absolute; left: 30px; font-size: 19px; font-weight: 700; color: var(--muted); }
.o4 .t { position: absolute; top: 132px; width: 300px; height: 120px; border: 2px solid var(--blue); border-top-width: 8px; background: #fff; display: flex; align-items: center; justify-content: center; font-size: 40px; font-weight: 800; color: var(--blue); }
.o4 .c { position: absolute; top: 322px; width: 300px; height: 90px; border: 2px solid var(--line); background: #fff; display: flex; align-items: center; justify-content: center; font-size: 28px; font-weight: 800; }
.b4 { position: absolute; border: 2px solid var(--line); background: #fff; display: flex; align-items: center; justify-content: center; text-align: center; font-size: 27px; font-weight: 800; line-height: 1.3; }
.b4.dash { border-style: dashed; font-size: 22px; color: var(--text); font-weight: 700; }
.hl { position: absolute; border: 5px solid """ + HL + """; z-index: 6; }
.hlt { position: absolute; background: """ + HL + """; color: #fff; font-size: 22px; font-weight: 800; padding: 6px 18px; z-index: 7; }
"""

HL_BOX = {  # 위치 장 금색 테두리 (x, y, w, h)
    "gate": (330, 368, 280, 312),
    "orch": (628, 250, 1034, 474),
    "trade": (655, 352, 980, 190),
}


def big4(hl=None):
    css = BIG4_CSS
    if hl:
        css += f'[data-k]{{opacity:.2}} [data-k="{hl}"]{{opacity:1}}'
        if hl != "orch":
            css += ".o4{border-color:#E3DED5}"
    lines = [(300, 440, 342, 440), (595, 440, 637, 440), (470, 500, 470, 557),
             (1650, 440, 1687, 440), (1755, 500, 1755, 557)]
    body = svg(lines) + """
<div class="b4" data-k="in" style="left:100px; top:380px; width:200px; height:120px;">고객 질문</div>
<div class="b4" data-k="gate" style="left:345px; top:380px; width:250px; height:120px;">입구 관문</div>
<div class="b4 dash" data-k="gate" style="left:345px; top:560px; width:250px; height:100px;">안내 · 되묻기</div>
<div class="o4">
  <div class="head" data-k="orch">오케스트레이터</div>
  <div class="grp" data-k="trade" style="top:94px;">공정 에이전트</div>
  <div class="t" data-k="trade" style="left:30px;">도배</div>
  <div class="t" data-k="trade" style="left:352px;">목공</div>
  <div class="t" data-k="trade" style="left:674px;">마루</div>
  <div class="grp" data-k="common" style="top:284px;">공통 담당</div>
  <div class="c" data-k="common" style="left:30px;">가이드</div>
  <div class="c" data-k="common" style="left:352px;">견적 설명</div>
  <div class="c" data-k="common" style="left:674px;">일정</div>
</div>
<div class="b4" data-k="out" style="left:1690px; top:380px; width:130px; height:120px; font-size:23px;">출력<br>검사</div>
<div class="b4" data-k="out" style="left:1690px; top:560px; width:130px; height:100px;">답</div>
<div class="bar" data-k="base" style="top:800px;"><span><strong>계산 엔진</strong>금액 · 날짜</span><span><strong>지식 검색</strong>시방서 · 법령</span></div>
"""
    if hl:
        x, y, w, h = HL_BOX[hl]
        body += f'<div class="hl" style="left:{x}px; top:{y}px; width:{w}px; height:{h}px;"></div>'
    return css, body


def B(*xs):
    return "".join(f"<p>· {x}</p>" for x in xs)


def d4(q, route, chip, steps, ans, ans_h=290, extra_lines=(), extra=""):
    """25기 상세 장: 01 질문 → (02 관문 → 담당) → 담당 칸 안 단계 → 실제 답."""
    lines = list(extra_lines)
    body = f'<div class="q4" style="left:100px; top:345px; width:340px; height:300px;"><h3><span class="num">01</span>고객 질문</h3><div class="bub">{q}</div></div>'
    if route:
        body += f'<div class="r4" style="left:490px; top:410px; width:200px; height:170px;"><h3><span class="num">02</span>관문</h3><p>{route}</p></div>'
        lines += [(440, 495, 487, 495), (690, 445, 767, 445)]
        px = 740
    else:
        lines += [(440, 445, 527, 445)]
        px = 500
    ix = px + 30
    iw = 1790 - ix
    body += f'<div class="panel" style="left:{px}px; top:300px; width:{1820 - px}px; height:{ans_h + 330}px;"></div>'
    body += f'<div class="pchip" style="left:{ix}px; top:280px;">{chip}</div>'
    k = len(steps)
    gap = 44
    w = (iw - gap * (k - 1)) / k
    mids = []
    for i, (n, title, inner, on) in enumerate(steps):
        x = ix + i * (w + gap)
        mids.append(int(x + w / 2))
        body += f'<div class="s4{" on" if on else ""}" style="left:{x:.0f}px; top:345px; width:{w:.0f}px; height:200px;"><h3><span class="num">{n}</span>{title}</h3>{inner}</div>'
        if i < k - 1:
            lines.append((int(x + w), 445, int(x + w + gap - 3), 445))
    lines.append((mids[-1], 545, mids[-1], 597))
    n, title, inner = ans
    body += f'<div class="a4" style="left:{ix}px; top:600px; width:{iw}px; height:{ans_h}px;"><h3><span class="num">{n}</span>{title}</h3>{inner}</div>'
    return svg(lines) + body + extra, mids


def g4():
    steps = [("02", "가리기", B("전화번호 · 동호수", "1,000자까지"), False),
             ("03", "규칙", B("버튼 답은 그대로", "공종 낱말 찾기"), False),
             ("04", "의도 분류기", B("학습한 작은 모델", "0.70 이상만 사용"), True)]
    ans = ("05", "보낼 곳",
           '<div class="p4"><div>범위 밖 → 안내</div><div>애매함 → 되묻기</div><div>하나 → 그 담당</div>'
           '<div class="on">섞임 → 오케스트레이터</div></div>'
           '<p class="why">이 질문은 목공 + 도배가 섞여서 → 오케스트레이터</p>')
    return d4("“거실 몰딩 바꾸고 도배도 새로 하려는데, 뭐부터 해요?”", None, "입구 관문", steps, ans, 225)[0]


def do4():
    steps = [("03", "질문 해석", B("요청 · 조건 나눠 읽기", "이 질문: 덧방 · 초배"), False),
             ("04", "검색", B("키워드 + 의미 검색", "시방서 · 안내서"), False),
             ("05", "조건부 답", B("조건 맞을 때만 답", "부족하면 되묻기"), True)]
    ans = ("06", "답",
           '<div class="say4">기존 벽지가 <b>합지라면 뜯지 않고 덧방</b>할 수 있고, 기존 벽지가 초배 역할을 하므로 별도 초배가 필요 없어요. '
           '다만 무늬나 색이 강한 벽지, <b>실크 등 코팅된 벽지, PVC 코팅 발포 벽지는 반드시 뜯어내야</b> 해요.</div>')
    return d4("“업체가 기존 벽지를 안 뜯고 초배도 없이 바로 바르던데 이래도 되나요?”", "도배 하나<br>→ 바로", "도배 에이전트", steps, ans, 250)[0]


def mo4():
    steps = [("03", "근거 검색", B("승인한 자료만", "키워드 + 임베딩"), False),
             ("04", "답 생성", B("문장마다 출처"), False),
             ("05", "독립 검증", B("한 번 더 확인", "부족하면 답 보류"), True)]
    ans = ("06", "답",
           '<div class="say4">표준품셈에서 기준으로 삼는 걸레받이 높이는 <b>75~120㎜</b>예요.</div>')
    return d4("“걸레받이 높이는 보통 어느 정도로 해요?”", "목공 하나<br>→ 바로", "목공 에이전트", steps, ans, 160)[0]


def fl4():
    vd = '<div class="v4"><div>남김 · 근거 있음 · 안내</div><div class="x">뺌 · 근거 없음 · 위험한 말</div></div>'
    steps = [("03", "도구 고르기", B("LLM은 고르기만", "검색 · 금액 · 되묻기"), True),
             ("04", "실행", B("코드가 실행", "금액은 계산 엔진"), True),
             ("05", "근거 검사", vd, False)]
    ans = ("06", "답",
           '<div class="say4"><b>강마루 시공 기간은 집을 본 뒤 업체가 정해요.</b> 믿집은 아직 바닥 공사 기간을 계산하지 않아요. …</div>'
           '<div class="calc4"><b>믿집 계산</b>23평 × 120,000원 = 2,760,000원 · 강마루 (자재 + 시공)</div>')
    body, mids = d4("“강마루 시공은 며칠 걸려요?”", "마루 하나<br>→ 바로", "마루 에이전트", steps, ans, 270)
    a, b = mids[0], mids[1]
    loop = svg([(b, 545, b, 572, "plain"), (b, 572, a, 572, "plain"), (a, 572, a, 548)],
               [(a + 14, 592, "최대 4차례 반복")])
    return body + loop


def trade4():
    cols = [("도배", "조건을 먼저 읽음", "키워드 + 의미", "해석 · 생성",
             [("질문 해석", ""), ("검색", ""), ("조건 맞으면 답", "on")]),
            ("목공", "따로 한 번 더 검증", "전용 색인 + 임베딩", "작성 · 검증",
             [("근거 검색", ""), ("답 생성", ""), ("독립 검증", "on")]),
            ("마루", "도구 고르기 반복", "마루 검색 + 답변 카드", "마루 + 공통 루프",
             [("도구 고르기", "on"), ("실행", "on"), ("근거 검사", "")])]
    out, lines = "", []
    for x, (nm, key, rag, guide, flow) in zip([100, 687, 1275], cols):
        out += (f'<div class="col4" style="left:{x}px;"><div class="nm">{nm}</div><div class="key">{key}</div>'
                f'<div class="kv"><span>검색</span>{rag}</div><div class="kv" style="top:196px"><span>지침</span>{guide}</div></div>')
        for i, (t, cls) in enumerate(flow):
            y = 520 + i * 100
            out += f'<div class="f4 {cls}" style="left:{x + 30}px; top:{y}px;">{t}</div>'
            if i < 2:
                lines.append((x + 272, y + 64, x + 272, y + 97))
        if nm.startswith("마루"):  # 실행 → 도구 고르기로 되돌아감
            rx = x + 515
            lines += [(rx, 652, rx + 14, 652, "plain"), (rx + 14, 652, rx + 14, 552, "plain"), (rx + 14, 552, rx + 3, 552)]
    return svg(lines) + out


def common4():
    cols = [("가이드", "다음 할 일 안내", [("공통 카드 읽기", ""), ("카드 + 다음 할 일", "on"), ("숫자 안 만듦", "x")]),
            ("견적 설명", "견적서가 왜 다른지", [("견적서 줄 읽기", ""), ("풀이 + 계산 상자", "on"), ("금액 안 만듦", "x")]),
            ("일정", "공정표 · 실측 일정", [("공정표 읽기", ""), ("초안 카드 + 버튼", "on"), ("확정 안 함", "x")])]
    out, lines = "", []
    for x, (nm, key, flow) in zip([100, 687, 1275], cols):
        out += f'<div class="col4" style="left:{x}px;"><div class="nm">{nm}</div><div class="key">{key}</div></div>'
        for i, (t, cls) in enumerate(flow):
            y = 440 + i * 120
            out += f'<div class="f4 {cls}" style="left:{x + 30}px; top:{y}px;">{t}</div>'
            if i < 2:
                lines.append((x + 272, y + 64, x + 272, y + 117))
    return svg(lines) + out


def orch4():
    s = orch_detail()
    return s.split('<div class="note">')[0]


def rat4():
    lines = [(372, 586, 372, 627), (959, 586, 959, 627), (1547, 586, 1547, 627)]
    def top(num, what, src):
        return f'<div class="big-n">{num}</div><p class="what">{what}</p><p class="who">{src}</p>'
    def bot(title, body):
        return f'<h3>{title}</h3><p>{body}</p>'
    return svg(lines) + f"""
<div class="lbl" style="left:100px; top:262px; font-size:20px;">연구에서 본 것</div>
<div class="card" style="left:100px; top:296px; width:545px; height:290px;">{top("약 15배", "다중 에이전트는 토큰을 약 15배 씀", "Anthropic (2025)")}</div>
<div class="card" style="left:687px; top:296px; width:545px; height:290px;">{top("최대 −70%", "순서대로 푸는 과제에선 성능이 떨어짐", "Kim et al. · Google (2025)")}</div>
<div class="card" style="left:1275px; top:296px; width:545px; height:290px;">{top("약 +50%", "하위 답을 다시 쓰지 않으면 오름", "LangChain (2025)")}</div>
<div class="lbl" style="left:100px; top:606px; font-size:20px; color:var(--blue);">믿집 설계</div>
<div class="card blue" style="left:100px; top:640px; width:545px; height:200px;">{bot("단일은 바로 담당에게", "나누기 · 합치기 건너뜀")}</div>
<div class="card blue" style="left:687px; top:640px; width:545px; height:200px;">{bot("되물은 담당이 이어서", "대화는 순서대로")}</div>
<div class="card blue" style="left:1275px; top:640px; width:545px; height:200px;">{bot("합칠 때 다시 안 씀", "공정 순서로 이어 붙임")}</div>
"""


def slides():
    b = big4()
    yield "큰 그림", "멀티 에이전트 구조", "관문이 보낼 곳을 정하고, 오케스트레이터가 담당을 부름", b[1], b[0]
    b = big4("gate")
    yield "입구 관문", "입구 관문", "고객 질문이 처음 들어오는 곳", b[1], b[0]
    yield "입구 관문", "입구 관문 상세 설명", "LLM 없이 규칙과 학습한 분류기로 보낼 곳을 정함", g4(), ""
    b = big4("orch")
    yield "오케스트레이터", "오케스트레이터", "질문을 담당에게 나눠 주는 곳", b[1], b[0]
    yield "오케스트레이터", "오케스트레이터 상세 설명", "단일은 담당을 바로 부르고, 복합만 나눠서 합침", orch4(), ""
    b = big4("trade")
    yield "공정 에이전트", "공정 에이전트", "공종마다 따로 만든 상담 담당", b[1], b[0]
    yield "공정 에이전트", "같은 틀, 다른 방식", "검색과 답 만드는 방식이 공종마다 다름", trade4(), ""
    yield "공정 에이전트", "도배 에이전트 상세 설명", "조건을 먼저 읽고, 근거가 맞을 때만 답함", do4(), ""
    yield "공정 에이전트", "목공 에이전트 상세 설명", "승인한 근거로만 답하고, 따로 검증함", mo4(), ""
    yield "공정 에이전트", "마루 에이전트 상세 설명", "LLM은 도구를 고르고, 코드가 실행함", fl4(), ""
    yield "공통 담당", "공통 담당", "가이드 · 견적 설명 · 일정, 숫자는 만들지 않음", common4(), ""
    yield "설계 근거", "왜 나누고 합치기만 하나", "연구 결과 세 가지 → 믿집 설계 세 가지", rat4(), RAT_CSS


def main():
    for old in HERE.glob("[0-9][0-9].*"):
        if old.suffix in (".html", ".png"):
            old.unlink()
    for old in HERE.glob("A[0-9].*"):
        old.unlink()
    pngs = []
    no, app = 28, 0
    for crumb, title, lead, body, css in slides():
        if crumb.startswith("부록"):
            app += 1
            label, stem = f"부록 {app}", f"A{app}"
        else:
            label, stem = str(no), str(no)
            no += 1
        html = HERE / f"{stem}.html"
        png = HERE / f"{stem}.png"
        html.write_text(page(label, crumb, title, lead, body, css), encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=1", "--window-size=1920,1080",
                        f"--screenshot={png}", html.as_uri()], capture_output=True, check=True)
        pngs.append(png)
    imgs = [Image.open(p).convert("RGB") for p in pngs]
    imgs[0].save(HERE / "agent-flow.pdf", save_all=True, append_images=imgs[1:])
    w, h, cols, pad = 470, 264, 4, 14
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (w + pad) + pad, rows * (h + pad) + pad), (238, 242, 247))
    for i, im in enumerate(imgs):
        sheet.paste(im.resize((w, h)), (pad + (i % cols) * (w + pad), pad + (i // cols) * (h + pad)))
    sheet.save(HERE / "sheet.png")
    print(len(pngs))


if __name__ == "__main__":
    main()

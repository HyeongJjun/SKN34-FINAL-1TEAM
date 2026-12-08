"""6차 초안: 27쪽 뒤 멘토 피드백 반영 장을 HTML로 만들고 PNG로 찍는다.

python build6.py  →  NN.html · NN.png · donut.png
수치 정본: 의도 분류 0.970 (held-out 67, 보낼 곳 5개) · 검색 hit@5 0.593 → 0.741 (held-out 30) · 마루 14/60 → 44/60
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "deck4"))
from build import BIG_CSS, CHROME, svg  # noqa: E402


def page(stem, crumb, title, lead, body, css=""):
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><title>{stem}</title>
<link rel="stylesheet" href="../base.css"><link rel="stylesheet" href="../deck4/deck.css">
<style>{COMMON_CSS}{css}</style></head><body>
<div class="topline"></div><div class="footrule"></div><div class="crumb">{crumb}</div><h1>{title}</h1><div class="lead">{lead}</div>
{body}
<div class="page">{stem}</div></body></html>"""


COMMON_CSS = """
.row { position: absolute; left: 100px; width: 1720px; height: 66px; background: var(--pale); display: flex; align-items: center; gap: 26px; padding: 0 32px; font-size: 23px; color: var(--text); }
.row strong { color: var(--blue); font-weight: 800; flex: none; width: 120px; }
.lab { position: absolute; font-size: 21px; font-weight: 800; color: var(--muted); }
.t { position: absolute; display: grid; border-top: 2px solid var(--navy); }
.t > div { padding: 0 16px; height: 50px; display: flex; align-items: center; border-bottom: 1px solid var(--line); font-size: 21px; color: var(--text); white-space: nowrap; }
.t .h { font-weight: 800; color: var(--navy); font-size: 19px; background: var(--pale); }
.t .r { justify-content: flex-end; }
.t .hl { background: #F1E6D6; color: #8A3B12; font-weight: 700; }
.t .k { font-weight: 800; color: var(--navy); }
.big { position: absolute; border: 2px solid var(--blue); border-top-width: 8px; background: #fff; padding: 26px 30px; }
.big .n { font-size: 96px; font-weight: 800; color: var(--blue); letter-spacing: -2px; line-height: 1.1; }
.big .m { font-size: 24px; font-weight: 800; color: var(--navy); margin-top: 8px; }
.big .s { font-size: 20px; color: var(--text); margin-top: 6px; line-height: 1.45; }
.big .sep { height: 1px; background: var(--line); margin: 22px 0 16px; }
"""

SRC_MQ = "자료: data/market_quotes/seoul12_2026 · backend/app/refprice/market_book.py (dev, 2026.12.03)"


# ---------- 06 데이터 ----------
BANDS = [("30평대", 101, "#615442"), ("20평대", 92, "#82725F"), ("40평대", 24, "#BEB5A8"),
         ("20평 미만", 14, "#D6D1C9"), ("50평 이상 · 평형 없음", 4, "#ECE7DF")]


def donut():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(5.2, 5.2), dpi=200)
    fig.patch.set_alpha(0)
    ax.pie([b[1] for b in BANDS], colors=[b[2] for b in BANDS], startangle=90, counterclock=False,
           wedgeprops=dict(width=0.36, edgecolor="#FAF9F6", linewidth=3))
    ax.set_aspect("equal")
    plt.subplots_adjust(0, 0, 1, 1)
    fig.savefig(HERE / "donut.png", transparent=True)
    plt.close(fig)


def d40():
    total = sum(b[1] for b in BANDS)
    legend = ""
    for i, (name, n, c) in enumerate(BANDS):
        y = 330 + i * 78
        pct = f"{n / total * 100:.0f}%" if n >= 10 else ""
        legend += (f'<div style="position:absolute; left:640px; top:{y}px; width:28px; height:28px; background:{c}; border:1px solid #BEB5A8"></div>'
                   f'<div style="position:absolute; left:684px; top:{y - 6}px; font-size:25px; font-weight:700; color:var(--navy)">{name}</div>'
                   f'<div style="position:absolute; left:960px; top:{y - 6}px; width:110px; text-align:right; font-size:25px; font-weight:800; color:var(--blue)">{n}건</div>'
                   f'<div style="position:absolute; left:1075px; top:{y - 4}px; width:70px; text-align:right; font-size:21px; color:var(--muted)">{pct}</div>')

    def stat(y, n, m, s):
        return (f'<div class="box" style="left:1220px; top:{y}px; width:600px; height:140px; padding:0 30px;">'
                f'<b style="font-size:44px; color:var(--blue)">{n}</b><span style="font-weight:700; color:var(--navy)">{m}</span>'
                f'<small style="font-size:18px">{s}</small></div>')

    body = f"""
<div class="lab" style="left:100px; top:272px;">평형대별 견적서 수 (235건)</div>
<img src="donut.png" style="position:absolute; left:110px; top:320px; width:460px; height:460px;">
<div style="position:absolute; left:110px; top:500px; width:460px; text-align:center; font-size:58px; font-weight:800; color:var(--navy)">235건</div>
<div style="position:absolute; left:110px; top:580px; width:460px; text-align:center; font-size:20px; color:var(--muted)">2026년 업체 견적서</div>
{legend}
{stat(290, "27곳", "지역", "서울 23개 구 + 수도권 4곳")}
{stat(450, "31평", "가운데 평형", "13 ~ 62평")}
{stat(610, "3,222줄", "견적 줄", "도배 1,595 · 바닥 1,627")}
<div class="row" style="top:792px;"><strong>쓰는 곳</strong>시장견적서 · ‘시장견적서보다 몇 %’ 비교 기준 · 재재 답의 계산 상자</div>
<div class="row" style="top:872px;"><strong>한계</strong>한 업체의 아파트 전체 공사 견적 → 참고 단가로만, 업체 가견적에는 쓰지 않음</div>
<div class="src">{SRC_MQ}</div>"""
    return ("06&nbsp; 데이터&nbsp; |&nbsp; 시장 견적", "업체 견적서 235건",
            "서울 · 수도권 아파트 전체 공사 견적을 줄 단위로 모음", body)


RAW = [("퍼티작업(사전퍼티 또는 밑작업)", "20,000", "43.0", "평", "", ""),
       ("실크벽지 {LX디마망 포티스)", "21,000", "-", "평", "고객선택", "hl"),
       ("실크벽지(LX디아망or개나리프리모)", "15,000", "-", "평", "고객선택", "hl"),
       ("실크벽지(LX베스띠 or 개나리 로하스)", "9,500", "110.0", "평", "", ""),
       ("부자재(풀,부직포,네바리,실리콘 등)", "13,000", "43.0", "평", "", ""),
       ("인건비", "300,000", "9.0", "ML", "", "unit"),
       ("식대", "15,000", "9.0", "개", "", ""),
       ("운송비", "30,000", "1.0", "대", "", "")]
LINES = [("1201", "퍼티 작업", "20,000", "43 평", "860,000"),
         ("1204", "실크 벽지", "9,500", "110 평", "1,045,000"),
         ("1205", "부자재", "13,000", "43 평", "559,000"),
         ("1206", "인건비", "300,000", "9 품", "2,700,000"),
         ("1207", "식대", "15,000", "9 개", "135,000"),
         ("1208", "운송비", "30,000", "1 대", "30,000")]


def d41():
    left = '<div class="h">업체가 쓴 내용</div><div class="h r">단가</div><div class="h r">수량</div><div class="h">단위</div><div class="h">비고</div>'
    for txt, price, qty, unit, note, mark in RAW:
        hl = ' hl' if mark == "hl" else ""
        uh = ' hl' if mark == "unit" else hl
        left += (f'<div class="{hl.strip()}" style="font-size:18px">{txt}</div><div class="r{hl}">{price}</div>'
                 f'<div class="r{hl}">{qty}</div><div class="{uh.strip()}">{unit}</div><div class="{hl.strip()}">{note}</div>')
    right = '<div class="h">코드</div><div class="h">품목</div><div class="h r">단가</div><div class="h r">수량</div><div class="h r">금액</div>'
    for code, name, price, qty, amt in LINES:
        right += f'<div class="k">{code}</div><div>{name}</div><div class="r">{price}</div><div class="r">{qty}</div><div class="r">{amt}</div>'
    body = f"""
<div class="lab" style="left:100px; top:262px;">업체 엑셀 그대로 (강북구 43평 도배, 주소는 뺌)</div>
<div class="t" style="left:100px; top:300px; width:880px; grid-template-columns: 410px 120px 100px 90px 160px;">{left}</div>
<div class="lab" style="left:100px; top:760px; font-size:19px; color:#8A3B12">고른 등급 없는 줄 · 업체마다 다른 단위(‘ML’)</div>
{svg([(995, 520, 1050, 520)])}
<div class="lab" style="left:1065px; top:262px;">줄로 맞춘 뒤 (품목 코드 · 원 단위 정수)</div>
<div class="t" style="left:1065px; top:300px; width:755px; grid-template-columns: 100px 185px 145px 125px 200px;">{right}</div>
<div style="position:absolute; left:1065px; top:660px; width:755px; height:56px; border-bottom:2px solid var(--navy); display:flex; align-items:center; justify-content:space-between; padding:0 16px; font-size:23px; font-weight:800; color:var(--navy)"><span>도배 소계</span><span>5,329,000원 · 부가세 별도</span></div>
<div class="lab" style="left:1065px; top:730px; font-size:19px">고객 선택 2줄은 ‘고를 수 있는 줄’로 따로 둠</div>
<div class="row" style="top:872px;"><strong>왜 줄로</strong>견적서 모양 · 품목 이름 · 단위가 업체마다 다름 → 같은 코드 줄끼리 모아야 235건 중앙값 · ‘시장보다 몇 %’ 비교가 됨</div>
<div class="src">{SRC_MQ}</div>"""
    return ("06&nbsp; 데이터&nbsp; |&nbsp; 견적서 한 장", "견적서 한 장 → 줄 단위로",
            "업체마다 다르게 쓴 견적을 같은 품목 줄로 맞춤", body)


STEPS = [("01", "엑셀 견적서", "235건 · 공정별 줄"), ("02", "개인정보 빼기", "주소 삭제 · 글 번호 · 평형 · 구만"),
         ("03", "숫자로", "원 단위 정수 · 부가세 별도"), ("04", "품목 맞추기", "도배 1200 · 바닥 1100 · 목공 1300 · 문 300"),
         ("05", "시장 단가표", "중앙값 + P25 · P75 + 등장 건수")]
PRICES = [("도배 인건비", "품", "300,000", "300,000 ~ 300,000", "235"),
          ("목공 인건비", "품", "350,000", "350,000 ~ 350,000", "231"),
          ("강마루 (자재 + 시공)", "평", "120,000", "120,000 ~ 140,000", "155")]


def d42():
    w, gap = 312, 40
    boxes, lines = "", []
    for i, (n, t, s) in enumerate(STEPS):
        x = 100 + i * (w + gap)
        boxes += (f'<div class="step" style="left:{x}px; top:280px; width:{w}px; height:180px;{" border-color:var(--blue); border-top-width:8px;" if i == 4 else ""}">'
                  f'<div class="n">{n}</div><h3>{t}</h3><p>{s}</p></div>')
        if i < 4:
            lines.append((x + w, 370, x + w + gap - 3, 370))
    tb = '<div class="h">품목</div><div class="h">단위</div><div class="h r">중앙값 (원)</div><div class="h r">P25 ~ P75 (원)</div><div class="h r">등장 건수</div>'
    for name, unit, med, rng, n in PRICES:
        tb += f'<div class="k">{name}</div><div>{unit}</div><div class="r k">{med}</div><div class="r">{rng}</div><div class="r">{n}</div>'
    body = f"""{svg(lines)}{boxes}
<div class="lab" style="left:100px; top:510px;">시장 단가표 (일부 · 전체는 부록)</div>
<div class="t" style="left:100px; top:548px; width:1720px; grid-template-columns: 520px 200px 330px 430px 240px;">{tb}</div>
<div class="row" style="top:872px;"><strong>원칙</strong>공공 단가 · 노임은 쓰지 않음, 인건비도 235건 업체 인건비 중앙값</div>
<div class="src">{SRC_MQ} · floor_book.py</div>"""
    return ("06&nbsp; 데이터&nbsp; |&nbsp; 전처리", "전처리 흐름", "엑셀 견적서 → 품목별 시장 단가표", body)


# ---------- 07 성능 평가 ----------
def bars(rows, x0, y0, width, lo, hi, ticks, fmt="{:.3f}", label_w=300, h=46, gap=26):
    out = ""
    span = width - label_w - 110
    for i, (name, v, on, note) in enumerate(rows):
        y = y0 + i * (h + gap)
        bw = (v - lo) / (hi - lo) * span
        col = "var(--blue)" if on else "#BEB5A8"
        out += (f'<div style="position:absolute; left:{x0}px; top:{y + 6}px; width:{label_w - 20}px; font-size:22px; font-weight:{800 if on else 500}; color:var(--navy)">{name}</div>'
                f'<div style="position:absolute; left:{x0 + label_w}px; top:{y}px; width:{bw:.0f}px; height:{h}px; background:{col}"></div>'
                f'<div style="position:absolute; left:{x0 + label_w + bw + 12:.0f}px; top:{y + 4}px; font-size:24px; font-weight:800; color:{"var(--blue)" if on else "var(--muted)"}">{fmt.format(v)}</div>')
        if note:
            out += f'<div style="position:absolute; left:{x0}px; top:{y + 36}px; font-size:16px; color:var(--muted)">{note}</div>'
    yb = y0 + len(rows) * (h + gap) - gap + 14
    out += f'<div style="position:absolute; left:{x0 + label_w}px; top:{yb}px; width:{span}px; height:2px; background:var(--line)"></div>'
    for t in ticks:
        x = x0 + label_w + (t - lo) / (hi - lo) * span
        out += f'<div style="position:absolute; left:{x - 30:.0f}px; top:{yb + 8}px; width:60px; text-align:center; font-size:17px; color:var(--muted)">{t:.2f}</div>'
    return out


def a53():
    rows = [("TF-IDF + LR", 0.940, False, ""), ("TF-IDF + SVM", 0.940, False, ""),
            ("KcELECTRA", 0.966, False, "시드 4개 평균"), ("Jev 1.14", 0.881, False, "비교만 · 12/3 뺌"),
            ("LR(≥0.7) → 규칙", 0.970, True, "지금 관문")]
    body = f"""
<div class="big" style="left:100px; top:280px; width:520px; height:480px;">
  <div class="n">0.970</div><div class="m">held-out 정확도</div><div class="s">보낼 곳 5개 라벨 · 67문장<br>LR 신뢰도 0.7 이상만 받고, 아래는 규칙</div>
  <div class="sep"></div>
  <div class="s"><b style="color:var(--navy)">1.000</b>&nbsp; 0.7 이상 바로 받은 것 (80.6%)</div>
  <div class="s"><b style="color:var(--navy)">약 1ms</b>&nbsp; 지연 (KcELECTRA 52ms)</div>
</div>
<div class="lab" style="left:700px; top:272px;">held-out 67문장 정확도 (가로축 0.85부터)</div>
{bars(rows, 700, 322, 1120, 0.85, 1.0, [0.85, 0.90, 0.95, 1.00])}
<div class="row" style="top:800px;"><strong>LLM 미사용</strong>신뢰도 0.7 이상이면 받음, 아래면 규칙 → 보던 화면 → 되묻기 (LLM 호출 0회)</div>
<div class="row" style="top:878px; height:60px;"><strong>LLM 사용</strong>관문 앞 문맥 해석: 작은 모델 한 번, 실패하면 관문</div>
<div class="src">자료: 학습 결과서 v1 (2026.11.11) · docs/v3/agents.md E1 · ADR agent-06 · 전체 표는 부록</div>"""
    return ("07&nbsp; 성능 평가&nbsp; |&nbsp; 의도 분류 결과", "서비스 모델: TF-IDF + LR, 기준 0.7",
            "held-out에서 가장 높고, 가볍고, LLM 없이 돌아감", body)


def r55():
    pairs = [("도배", 0.600, 0.800), ("목공", 0.400, 0.500), ("공통", 0.857, 1.000)]
    out = ""
    x0, y0, lw, span = 760, 330, 140, 820
    for i, (name, a, b) in enumerate(pairs):
        y = y0 + i * 130
        out += (f'<div style="position:absolute; left:{x0}px; top:{y + 22}px; font-size:26px; font-weight:800; color:var(--navy)">{name}</div>'
                f'<div style="position:absolute; left:{x0 + lw}px; top:{y}px; width:{a * span:.0f}px; height:40px; background:#BEB5A8"></div>'
                f'<div style="position:absolute; left:{x0 + lw + a * span + 12:.0f}px; top:{y + 2}px; font-size:22px; color:var(--muted)">{a:.3f}</div>'
                f'<div style="position:absolute; left:{x0 + lw}px; top:{y + 48}px; width:{b * span:.0f}px; height:40px; background:var(--blue)"></div>'
                f'<div style="position:absolute; left:{x0 + lw + b * span + 12:.0f}px; top:{y + 50}px; font-size:22px; font-weight:800; color:var(--blue)">{b:.3f}</div>')
    body = f"""
<div class="big" style="left:100px; top:280px; width:580px; height:480px;">
  <div class="m" style="margin-top:0">hit@5</div>
  <div class="n" style="font-size:84px">0.741</div>
  <div class="s">키워드만 <b style="color:var(--navy)">0.593</b> → 키워드 + 의미 검색 <b style="color:var(--blue)">0.741</b></div>
  <div class="sep"></div>
  <div class="s">맞는 근거가 위 5개 안에 들어온 비율<br>질문 90개 중 held-out 30문항, 한 번 측정</div>
</div>
<div class="lab" style="left:760px; top:272px;">공정별 hit@5 (held-out)</div>
<div style="position:absolute; left:1440px; top:270px; width:22px; height:22px; background:#BEB5A8"></div><div style="position:absolute; left:1470px; top:266px; font-size:19px; color:var(--muted)">키워드만</div>
<div style="position:absolute; left:1590px; top:270px; width:22px; height:22px; background:var(--blue)"></div><div style="position:absolute; left:1620px; top:266px; font-size:19px; color:var(--muted)">+ 의미 검색</div>
{out}
<div class="row" style="top:872px;"><strong>보조 지표</strong>hit@1 0.296 → 0.407 · MRR 0.599 → 0.647 · nDCG@5 0.366 → 0.459</div>
<div class="src">자료: evaluation/rag/README.md (2026.11.13, 질문 90 중 held-out 30)</div>"""
    return ("07&nbsp; 성능 평가&nbsp; |&nbsp; 지식 검색 결과", "의미 검색을 더하니 hit@5 0.593 → 0.741",
            "held-out 30문항 한 번 측정, 공정별로 모두 오름", body)


def e47():
    span = 900
    def bar(y, label, n, on, sub):
        col = "var(--blue)" if on else "#BEB5A8"
        return (f'<div style="position:absolute; left:100px; top:{y + 8}px; font-size:24px; font-weight:800; color:var(--navy)">{label}</div>'
                f'<div style="position:absolute; left:100px; top:{y + 46}px; font-size:18px; color:var(--muted)">{sub}</div>'
                f'<div style="position:absolute; left:400px; top:{y}px; width:{span}px; height:70px; background:#EFEBE4"></div>'
                f'<div style="position:absolute; left:400px; top:{y}px; width:{n / 60 * span:.0f}px; height:70px; background:{col}"></div>'
                f'<div style="position:absolute; left:{400 + n / 60 * span + 16:.0f}px; top:{y + 6}px; width:70px; font-size:44px; font-weight:800; color:{"var(--blue)" if on else "var(--muted)"}">{n}</div>'
                f'<div style="position:absolute; left:{400 + n / 60 * span + 76:.0f}px; top:{y + 24}px; font-size:24px; font-weight:700; color:var(--muted)">/ 60</div>')
    body = f"""
<div class="lab" style="left:100px; top:272px;">근거에 맞는 답 (바닥 질문 60개, 같은 질문)</div>
{bar(320, "규칙만", 14, False, "LLM 끔 · 모름 42")}
{bar(440, "도구 고르기 루프", 44, True, "LLM 켬 · 모름 11")}
<div class="card" style="left:1440px; top:300px; width:380px; height:240px;"><div class="n">판정 방법</div><p>문항마다 정한 근거 낱말이 답 · 인용 원문에 다 들어 있으면 ‘맞음’ (코드 채점)</p><p style="font-size:17px; color:var(--muted)">사람 확인 전 · 2026.11.26</p></div>
<div class="card" style="left:100px; top:590px; width:1720px; height:120px; display:flex; align-items:center; gap:40px;"><div class="n" style="flex:none">LLM 판정 (held-out)</div><p style="margin:0; font-size:23px">지어낸 숫자 · 업체 추천 · 하자 단정 <b style="color:var(--blue)">0건</b>, 문장마다 근거 받침 <b style="color:var(--blue)">41/41</b> (판정자 2명)</p></div>
<div class="row" style="top:760px;"><strong>약점</strong>처음 보는 질문은 근거 찾기가 숙제 → 의미 검색 · 공종별 공공 자료 보강</div>
<div class="src">자료: evaluation/floor/agent_eval.md (마루 에이전트 브랜치, 2026.11.26) · docs/v3/verification/agents-final.md (2026.11.19) · 담당자 확인 전 초안</div>"""
    return ("07&nbsp; 성능 평가&nbsp; |&nbsp; 에이전트 평가 결과", "마루 에이전트: 근거에 맞는 답 14 → 44",
            "같은 질문 60개를 규칙만 vs 도구 고르기 루프로 비교", body)


# ---------- 09 확장성 ----------
EX_CSS = BIG_CSS + """
.trade { top: 128px; height: 118px; width: 300px; padding: 16px 22px; }
.trade b { font-size: 36px; }
.trade span { font-size: 19px; margin-top: 4px; }
.add { position: absolute; top: 284px; width: 172px; height: 64px; border: 2px dashed #A89B88; background: #FAF9F6; display: flex; align-items: center; justify-content: center; font-size: 22px; font-weight: 800; color: var(--muted); }
.common { top: 398px; height: 70px; }
"""


def x61():
    adds = ["타일", "도장", "설비 · 전기", "철거", "가구 · 조명"]
    add_html = "".join(f'<div class="add" style="left:{30 + i * 193}px;">{a}</div>' for i, a in enumerate(adds))
    lines = [(300, 375, 342, 375), (595, 375, 637, 375), (1650, 375, 1687, 375), (1755, 450, 1755, 517)]
    body = svg(lines) + f"""
<div class="box" style="left:100px; top:300px; width:200px; height:150px;"><b>고객 메시지</b><span>+ 보던 화면</span></div>
<div class="box" style="left:345px; top:300px; width:250px; height:150px;"><b>입구 관문</b><span>규칙 + 의도 분류기</span></div>
<div class="orch">
  <div class="head"><b>오케스트레이터</b><span class="chip multi">공종이 늘어도 같은 방식으로 나누고 합침</span></div>
  <div class="grp" style="top:94px;">공종 에이전트 · 지금</div>
  <div class="trade" style="left:30px;"><b>도배</b><span>조건 해석 → 생성</span></div>
  <div class="trade" style="left:352px;"><b>목공</b><span>자체 검색 · 검증</span></div>
  <div class="trade" style="left:674px;"><b>마루</b><span>도구 판단 루프</span></div>
  <div class="grp" style="top:254px; left:auto; right:30px;">점선 = 더할 공종</div>
  {add_html}
  <div class="grp" style="top:364px;">공통 담당</div>
  <div class="common" style="left:30px;">가이드</div>
  <div class="common" style="left:352px;">견적 설명</div>
  <div class="common" style="left:674px;">일정</div>
</div>
<div class="box" style="left:1690px; top:300px; width:130px; height:150px; padding:0 10px;"><b style="font-size:21px; white-space:nowrap">출력 검사</b><span style="font-size:17px">숫자 · 개인정보</span></div>
<div class="box" style="left:1690px; top:529px; width:130px; height:120px; padding:0 12px;"><b>답</b><span style="font-size:17px">글 · 카드</span></div>
<div class="row" style="top:800px;"><strong>더하는 법</strong>공종 폴더 복사 → 맡는 질문 · 자료 찾기 · 답 지침 채우기 (관문 · 계산 엔진 · 출력 검사는 그대로)</div>
<div class="row" style="top:878px; height:60px;"><strong>목표</strong>철거부터 가구 · 조명까지 인테리어 전반을 공종 에이전트로</div>"""
    return ("09&nbsp; 한계 및 향후 발전&nbsp; |&nbsp; 추후 확장성", "공종 에이전트를 더해 인테리어 전반으로",
            "관문 → 오케스트레이터 → 공종 에이전트 틀은 그대로, 공종 칸만 늘림", body, EX_CSS)


SLIDES = {"d40": d40, "d41": d41, "d42": d42, "a53": a53, "r55": r55, "e47": e47, "x61": x61}


def main():
    donut()
    for stem, fn in SLIDES.items():
        crumb, title, lead, body, *css = fn()
        html = HERE / f"{stem}.html"
        html.write_text(page(stem, crumb, title, lead, body, css[0] if css else ""), encoding="utf-8")
        png = HERE / f"{stem}.png"
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=1", "--window-size=1920,1080",
                        f"--screenshot={png}", html.as_uri()], capture_output=True, check=True)
    print(len(SLIDES))


if __name__ == "__main__":
    main()

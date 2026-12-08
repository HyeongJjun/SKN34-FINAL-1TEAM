"""진행 패널 개선판: 장면별 1440×900 HTML 만들기(성민 v4 바탕)."""
import pathlib
HERE = pathlib.Path(__file__).parent
BAND = ["집 정보", "시장견적서", "업체", "실측", "견적서", "공사 날짜", "공사"]
STEPS = ["우리 집 정보", "시장견적서", "업체 담기", "실측 날짜", "견적서 · 업체 확정", "공사 날짜", "공사", "끝 확인 · 리뷰"]
HIST = [
    ("우리 집 정보", "나", "12.3", "연희동 · 84㎡ · 살면서 공사"),
    ("시장견적서", "재재", "12.3", "3개 공정 1,021만 원 · 순서 목공 → 마루 → 도배"),
    ("업체 담기 · 실측 요청", "나", "12.3", "목공 1 · 마루 1 · 도배 3곳"),
    ("실측", "재재 제안", "12.9", "3곳을 하루에 · 집에 한 번만"),
    ("업체 확정", "나", "12.11", "979만 원 · 시장견적서보다 42만 원 낮음"),
    ("공사 날짜", "나", "12.12", "12.17 ~ 12.30 · 겹침 없음"),
    ("공사", "업체", "12.30", "3개 공정 끝 · 최종견적서 3장"),
]
CSS = (HERE / "style.css").read_text(encoding="utf-8")

def band(i, sub):
    b = min(i, 6)
    cells = "".join(f'<div class="st{" d" if k < b or i >= 8 else (" n" if k == b else "")}">{n}{f"<small>{sub}</small>" if k == b and i < 8 else ""}</div>' for k, n in enumerate(BAND))
    return f'<div class="steps">{cells}</div>'

def bars(rows, axis):
    r = "".join(f'<div class="gr"><span>{a}</span><div><b class="{c}" style="left:{l}%;width:{w}%">{t}</b></div></div>' for a, l, w, t, c in rows)
    return f'<div class="ax">{r}<div class="days">{"".join(f"<span>{x}</span>" for x in axis)}</div></div>'

def panel(sc, fold_open=False):
    i = sc["now"]
    done = HIST[: min(i, 7)] if i < 8 else HIST
    h = ['<div class="bh"><div><small>진행 · 재재가 들고 있어요</small><b>연희동 우리 집</b></div><span class="fold" title="접기">⇥</span></div>']
    if sc.get("banner"):
        h.append(f'<div class="ban">✓ {sc["banner"]}</div>')
    if done:
        last = done[-1]
        if fold_open:
            items = "".join(f'<li><span class="dot d">✓</span><div class="t">{t} <span class="who">{w}</span><span class="when">{d}</span></div><div class="s">{s}</div></li>' for t, w, d, s in done)
            h.append(f'<div class="fl open"><span>끝난 단계 {len(done)}개</span><em>접기 ⌃</em></div><ul class="tl">{items}</ul>')
        else:
            h.append(f'<div class="fl"><span class="ck">✓</span><span>끝난 단계 {len(done)}개<small>마지막 · {last[0].split(' · ')[0]} {last[2]}</small></span><em>펼치기 ⌄</em></div>')
    n = sc["card"]
    if n:
        h.append(f'<div class="card"><small>지금 할 일{f" · {n.get('who')}" if n.get("who") else ""}</small><b>{n["title"]}</b><p>{n["why"]}</p>{n["rows"]}'
                 + (f'<div class="acts"><span class="btn">{n["btn"]}</span>{f"<span class=\"btn w\">{n['btn2']}</span>" if n.get("btn2") else ""}</div>' if n.get("btn") else "")
                 + (f'<p class="hint">{n["hint"]}</p>' if n.get("hint") else "") + '</div>')
    if i < 7:
        nx = STEPS[i + 1]
        rest = STEPS[i + 2:]
        h.append(f'<div class="nx"><span class="dot l"></span><div><b>다음 · {nx}</b><small>{sc.get("nexthint", "")}</small></div></div>')
        if rest and not fold_open:
            h.append(f'<div class="rest">남은 단계 {len(rest)}개 · {" → ".join(rest)}</div>')
    f = sc["foot"]
    h.append('<div class="foot">' + "".join(f"<a><small>{a}</small><b>{b}</b></a>" for a, b in f) + '</div><div class="lk"><span>우리 집 정보 ›</span><span>업체 모두 보기 ›</span><span>결정 기록 ›</span></div>')
    return '<aside class="bd">' + "".join(h) + "</aside>"

def page(sc, fold_open=False, rail=False):
    chat = f'<div class="chat">{sc["chat"]}</div>'
    side = '<div class="cov"></div><aside class="rail"><span class="fold">⇤</span>' + "".join(f'<i class="{"d" if k < sc["now"] else ("n" if k == sc["now"] else "")}" title="{s}"></i>' for k, s in enumerate(STEPS)) + f'<b>지금</b><small>{sc["short"]}</small></aside>' if rail else panel(sc, fold_open)
    wide = " wide" if rail else ""
    return f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><link rel="stylesheet" href="../tokens.css"><style>{CSS}</style></head><body class="{wide}"><div class="pname">연희동 우리 집 ⌄</div>{band(sc["now"], sc["sub"])}{chat}{side}<span class="tag">개선판 · 숫자는 예시</span></body></html>'

AI = lambda body: f'<div class="ai"><div class="av">재재</div><div class="bub">{body}</div></div>'
ME = lambda t: f'<div class="me"><span>{t}</span></div>'
SLOT = lambda n: '<span class="slot">' + "".join('<i class="f"></i>' if k < n else "<i></i>" for k in range(3)) + "</span>"
def rows(items):
    return '<div class="rows">' + "".join(f'<div><b>{a}</b><span>{b}</span><em class="{c}">{d}</em></div>' for a, b, d, c in items) + "</div>"

SC = [
 dict(id="s1", now=1, sub="금액 보기", short="시장견적서", chat=ME("목공이랑 마루, 도배 같이 하고 싶어") + AI("<p>세 공정을 같이 하면 <b>목공 → 마루 → 도배</b> 순서로 해요. 시장 단가로 계산한 시장견적서가 나왔어요.</p><div class='sum'><div><small>목공</small><b>207만 원</b></div><div><small>마루</small><b>321만 원</b></div><div><small>도배</small><b>492만 8,000원</b></div><div class='t'><small>합계 · 부가세 포함</small><b>1,021만 원</b></div></div><p style='margin:10px 0 0'><span class='btn'>줄별 근거 보기</span></p>"),
      card=dict(title="시장견적서 읽어 보기", why="공정마다 무엇이 들어 있는지 한 번 보면 업체 견적을 비교하기 쉬워요", rows=rows([("목공", "몰딩 · 걸레받이 · 문", "207만 원", ""), ("마루", "강마루 · 철거 포함", "321만 원", ""), ("도배", "실크 · 방 3개", "492만 원", "")]), btn="대화에서 보기 ↓"),
      nexthint="공정마다 3곳까지 담아 실측을 받아요", foot=[("시장견적서", "1,021만 원"), ("예상 공사", "12.17~1.2"), ("서류", "1개 ›")]),
 dict(id="s2", now=2, sub="3개 공정 고르는 중", short="업체 담기", chat=ME("도배 업체 더 보여 줘") + AI("<p>도배는 지금 <b>알뜰도배 1곳</b>을 담았어요. 고르실 때 본 3가지(시장견적서 ±10% · 리뷰 30개 넘게 · 실측비 없음)에 맞춘 수를 같이 보여 드려요.</p><div class='vc'><div class='v on'><b>알뜰도배</b> <span class='ok'>담음</span><div class='p'>426만 3,220원</div><div class='c'>★ 3.4 · 리뷰 44 · 맞춘 수 2/3</div></div><div class='v'><b>바로도배</b><div class='p'>497만 2,220원</div><div class='c'>★ 4.2 · 리뷰 39 · 맞춘 수 3/3</div></div></div><p style='margin:10px 0 0'><span class='btn'>바로도배 담기</span> <span class='btn w'>전체 업체 보기</span></p>"),
      card=dict(title="업체 담기", why="공정마다 3곳까지 담으면 실측 뒤 견적을 비교할 수 있어요", rows=rows([("목공", SLOT(1) + " 나무결목공", "2곳 더", ""), ("마루", SLOT(1) + " 이마루", "2곳 더", ""), ("도배", SLOT(1) + " 알뜰도배", "2곳 더", "")]), btn="업체 보기", btn2="이대로 실측 요청"),
      nexthint="업체가 날짜를 내면 재재가 하루에 몰아 드려요", foot=[("시장견적서", "1,021만 원"), ("예상 공사", "12.17~1.2"), ("서류", "1개 ›")]),
 dict(id="s3", now=3, sub="날짜 수락", short="실측 날짜", chat=AI("<p>업체 다섯 곳이 실측 날짜를 냈어요. <b>12.9(화)</b>에 세 공정을 한 번에 받을 수 있어요. 집에 한 번만 계시면 돼요.</p>" + bars([("나무결목공", 2, 30, "오전 10시", ""), ("이마루", 36, 30, "오후 1시", ""), ("알뜰도배", 68, 30, "오후 4시", "")], ["12.9(화) 9시", "12시", "15시", "18시"]) + "<p style='margin:10px 0 0'><span class='btn'>12.9(화)로 한 번에 수락</span> <span class='btn w'>업체마다 고르기</span></p>"),
      card=dict(who="답 기한 12.5 18시", title="실측 날짜 수락", why="재재가 세 업체를 12.9(화) 하루로 몰았어요 · 겹침 없음", rows=bars([("목공", 2, 30, "10시", ""), ("마루", 36, 30, "13시", ""), ("도배", 68, 30, "16시", "")], ["9시", "12시", "15시", "18시"]), btn="12.9로 한 번에 수락", hint="바로도배 · 새길도배는 12.11(목)만 돼요. 따로 수락할 수 있어요"),
      nexthint="업체가 실측 견적서를 보내면 실측 끝이에요", foot=[("시장견적서", "1,021만 원"), ("실측", "12.9(화)"), ("서류", "1개 ›")]),
 dict(id="s4", now=4, sub="견적서 비교", short="업체 확정", chat=AI("<p>실측 견적서가 모두 왔어요. 도배는 세 곳 중 <b>알뜰도배가 418만 원</b>으로 가장 낮고, 철거 · 폐기물이 들어 있어요.</p><div class='sum'><div><small>알뜰도배</small><b>418만 원</b></div><div><small>바로도배</small><b>455만 원</b></div><div><small>새길도배</small><b>471만 원</b></div><div class='t'><small>시장견적서 도배</small><b>492만 원</b></div></div><p style='margin:10px 0 0'><span class='btn'>알뜰도배로 확정</span> <span class='btn w'>줄별로 비교</span></p>"),
      card=dict(title="견적서 확인 · 업체 확정", why="견적서를 확인해야 비교에 들어가요. 확정은 공정마다 따로 해요", rows=rows([("목공", "나무결목공 1곳", "확정 기다림", "w"), ("마루", "이마루 1곳", "확정 기다림", "w"), ("도배", "3곳 중 최저 알뜰도배", "418만 원", "")]), btn="견적서 비교"),
      nexthint="업체 날짜를 한 축에 놓고 겹침을 봐요", foot=[("업체 견적 합계", "979만 원"), ("예상 공사", "12.17~1.2"), ("서류", "4개 ›")]),
 dict(id="s5", now=5, sub="한 번에 수락", short="공사 날짜", chat=AI("<p>확정한 세 업체가 공사 날짜를 냈어요. 순서(목공 → 마루 → 도배)도 맞고 <b>겹치는 날이 없어요</b>. 12.25 공휴일도 비어 있어요.</p>" + bars([("목공", 0, 14, "12.17~18", ""), ("마루", 20, 21, "12.21~23", ""), ("도배", 50, 21, "12.28~30", "")], ["12.17(목)", "12.21", "12.25 공휴일", "12.31"]) + "<p style='margin:10px 0 0'><span class='btn'>3개 공정 한 번에 수락</span> <span class='btn w'>하나씩 보기</span></p>"),
      card=dict(title="공사 날짜 한 번에 수락", why="세 업체 날짜가 겹치지 않고 순서도 맞아요", rows=bars([("목공", 0, 14, "", ""), ("마루", 20, 21, "", ""), ("도배", 50, 21, "", "")], ["12.17", "12.21", "12.25", "12.31"]), btn="3개 공정 한 번에 수락"),
      nexthint="공사 전: 관리사무소 신고 · 엘리베이터 보양", foot=[("확정 금액", "979만 원"), ("공사", "12.17~12.30"), ("서류", "5개 ›")]),
 dict(id="s6", now=6, sub="마루 공사 중", short="공사 중", chat=AI("<p>오늘(12.22)은 <b>마루 공사 이틀째</b>예요. 목공은 12.18에 끝났어요. 추가 금액이 생기면 사진과 이유를 먼저 받으세요. 추가 금액 · 하자는 업체와 직접 이야기해요.</p>" + bars([("목공", 0, 14, "끝", "dn"), ("마루", 20, 21, "공사 중", ""), ("도배", 50, 21, "12.28 시작", "s")], ["12.17", "12.21", "오늘 12.22", "12.31"])),
      card=dict(who="오늘 12.22", title="마루 공사 중 · 이틀째", why="끝나면 업체가 최종견적서를 보내요", rows=rows([("목공", "12.17~18", "끝 ✓", "k"), ("마루", "12.21~23", "공사 중", ""), ("도배", "12.28~30", "남음", "m")]), btn="공정표 보기"),
      nexthint="세 업체 최종견적서를 확인하고 리뷰를 써요", foot=[("확정 금액", "979만 원"), ("공사", "12.17~12.30"), ("서류", "6개 ›")]),
 dict(id="s7", now=8, sub="", short="끝", banner="공사가 모두 끝났어요 · 12.30", chat=AI("<p>세 공정이 모두 끝났어요. 최종견적서 세 장이 왔고 <b>합계 979만 원</b>이에요(부가세 포함). 들뜬 곳 · 이음새를 한 번 보고, 공사한 업체 리뷰를 남겨 주세요.</p><p style='margin:10px 0 0'><span class='btn'>최종견적서 보기</span> <span class='btn w'>리뷰 쓰기</span></p>"),
      card=dict(title="리뷰 쓰기", why="공사한 업체마다 남길 수 있어요", rows=rows([("목공", "나무결목공", "리뷰 쓰기 ›", ""), ("마루", "이마루", "리뷰 쓰기 ›", ""), ("도배", "알뜰도배", "다 썼어요 ✓", "k")]), btn="최종견적서 3장 보기"),
      foot=[("최종 금액", "979만 원"), ("공사", "12.17~12.30"), ("서류", "9개 ›")]),
]
out = HERE / "pages"; out.mkdir(exist_ok=True)
for sc in SC:
    (out / f"{sc['id']}.html").write_text(page(sc), encoding="utf-8")
(out / "f-open.html").write_text(page(SC[4], fold_open=True), encoding="utf-8")
(out / "f-rail.html").write_text(page(SC[1], rail=True), encoding="utf-8")
print("ok")

"""일정: 예상 · 확정 공정표 읽어 주기 + 실측 일정 AI 초안 카드(L22, 여섯 번째 에이전트 없음).

- 날짜 · 기간 · 추천일은 저장된 확정 실측과 계산 엔진 결과만 옮긴다. AI는 날짜를 만들지 않는다.
- 초안 카드: 희망 기간 · 보낼 업체 · [고른 곳에 요청 보내기]. 보내기 · 날짜 확정은 고객이 누른다(AI는 안 함).
- 업체가 기간을 답한 뒤: 추천 반나절 + 쓴 산식(계산 엔진 basis) + [달력에서 고르기].
"""

import re

from app.agent.v3 import templates
from app.agent.v3.answer import (
    AFTER,
    DATE_ONLY,
    KB,
    ORDER,
    Part,
    Task,
    calc_box,
    knowledge,
    plan_blocks,
    plan_box,
    plan_lines,
    plan_order,
    plan_range,
)
from app.agent.v3.schemas import (
    CalcBox,
    Choice,
    DraftCard,
    Section,
    Sentence,
    UiCard,
    VisitRequestFact,
)
from app.agent.v3.trades import BY_CODE, ORDER_RULES, rules, trades_in

VISIT_Q = re.compile(r"실측|방문\s*(?:날|일정)|희망\s*기간|반나절|언제\s*와|요청\s*(?:보내|초안)")
CHANGE_Q = re.compile(r"연기|미루|미뤄|바꾸|바꿔|변경|늦춰|당겨|당길")
VISIT_VIEWS = ("visit_request", "visits", "pick")
PLAN_CHANGE = "날짜 바꾸기는 공정표 화면에서 해요. 업체가 연기를 요청하면 승인할지 직접 골라요."
BOOKED_Q = re.compile(r"잡(?:혔|혀|힌)|정해(?:졌|져|진)|확정|예약|수락")
VISIT_DATE_Q = re.compile(r"언제|날짜|일정|며칠|몇\s*일|무슨\s*날")
DRAFT_Q = re.compile(
    r"초안|희망\s*기간|추천|가능|언제.*좋|요청\s*보내|취소|방법|절차|잡(?:아|을|으)|"
    r"(?:예약|확정)\s*(?:해|하|할)|정해\s*줘"
)
GENERIC_VISIT_DATE = re.compile(
    r"(?:우리\s*집\s*)?(?:실측|방문)\s*(?:일정|날짜|예약)?(?:은|는|이|가|을|를)?"
    r"\s*(?:언제(?:로)?|며칠|몇\s*일|무슨\s*날)?\s*"
    r"(?:(?:잡혔|정해졌|확정됐|확정되었|예약됐|예약되었)(?:어|어요|니|나요|죠|지|습니까)|"
    r"(?:잡혀|정해져|확정돼|예약돼)(?:요|\s*있(?:어요|나요|죠|습니까))|"
    r"(?:확정|예약)(?:이에요|인가요)?|"
    r"예요|인가요|이에요|알려\s*(?:줘|주세요)|와요|오나요|오세요)?[\s?!.]*"
)


def vendor_mention(text: str, vendor: str, *, strict: bool = False) -> re.Match[str] | None:
    """DB 업체명의 정확한 범위만 찾는다. 자유 모드는 기존 조회 문형 경계도 유지한다."""
    boundary = r"(?=$|[?!.·,]|(?:은|는|이|가|을|를|의|도|만|와|과|이랑|랑|하고|에서|에게)(?=$|\W)"
    boundary += r"|\s+(?:실측|방문|예약|일정|날짜|언제))" if strict else r"|\W)"
    return re.search(
        r"(?<!\w)" + re.escape(" ".join(vendor.split())) + boundary,
        " ".join(text.split()),
        re.IGNORECASE,
    )


def rule_visit_targets(text: str, rows: list[VisitRequestFact]) -> list[VisitRequestFact] | None:
    """모델 없이 해석 가능한 완결된 실측일 조회만 선택한다."""
    text = " ".join(text.split())
    if not (BOOKED_Q.search(text) or VISIT_DATE_Q.search(text)):
        return None
    if GENERIC_VISIT_DATE.fullmatch(text):
        return rows
    matches = []
    for row in rows:
        name = vendor_mention(text, row.vendor, strict=True)
        if name is None:
            continue
        tail = re.sub(r"^(?:은|는|이|가|을|를|의|만)(?=$|\W)", "", text[name.end() :], count=1)
        rest = (text[: name.start()] + tail).strip()
        if GENERIC_VISIT_DATE.fullmatch(rest):
            matches.append(row)
    return matches or None


def _booked(task: Task) -> list[str] | None:
    """확정일 조회 대상과 저장 상태를 분리해 확인한다."""
    text = " ".join((task.visit_question if task.visit_question is not None else task.text).split())
    target = task.visit_target
    clarify = [
        "어느 업체와 공정의 실측 날짜를 확인할까요? 실측 화면에서 확정 상태를 확인해 주세요."
    ]
    no_date = ["확정된 실측 날짜가 없어요. 실측 화면에서 요청 상태를 확인해 주세요."]
    if target is not None and target.kind == "ambiguous":
        return clarify
    if (
        CHANGE_Q.search(text)
        or DRAFT_Q.search(text)
        or CHANGE_Q.search(task.text)
        or DRAFT_Q.search(task.text)
    ):
        return None
    confirmed = BOOKED_Q.search(text)
    if target is None and not confirmed and not VISIT_DATE_Q.search(text):
        if text != task.text and (BOOKED_Q.search(task.text) or VISIT_DATE_Q.search(task.text)):
            return clarify
        return None
    rows = task.facts.visit_requests if task.facts else []
    if not rows:
        if (confirmed or target is not None) and task.facts is not None:
            return ["이 공사에 " + no_date[0]]
        return None

    matches = []
    if target is not None:
        from app.agent.v3.gate import parts_of

        if len(parts_of(task.visit_question or task.text)) != 1:
            return clarify
        mentioned = {row.vendor for row in rows if vendor_mention(text, row.vendor)}
        if target.kind == "named":
            if mentioned - {target.vendor}:
                return clarify
            matches = [
                row
                for row in rows
                if row.vendor == target.vendor
                and (target.trade is None or row.trade == target.trade)
            ]
        elif (
            target.kind == "generic"
            and not mentioned
            and not target.vendor
            and not target.trade
            and GENERIC_VISIT_DATE.fullmatch(text)
        ):
            matches = rows
    else:
        # 문맥 해석이 없으면 원문 전체가 단일 조회 형식인 경우만 답한다.
        matches = rule_visit_targets(text, rows) or []
    # 이름이 같아도 서로 다른 업체·공종이면 하나로 고르지 않는다.
    identities = {(row.vendor_id, row.trade) for row in matches}
    if len(identities) != 1 or any(row.vendor_id is None for row in matches):
        return clarify
    booked = [row for row in matches if row.status == "booked" and row.day is not None]
    if not booked:
        return [f"{matches[0].vendor} ({BY_CODE[matches[0].trade].ko})의 " + no_date[0]]
    if len(booked) != 1:
        return clarify
    row = booked[0]
    return [f"{row.vendor} ({BY_CODE[row.trade].ko}) 실측 확정 날짜는 {templates.md(row.day)}예요."]


# 공종 사이 순서만 묻는 완결된 단문. 공법·기간·가격 등 별도 요청은 기존 담당에게 보낸다.
_WOOD_FIRST = re.compile(
    r"(?:(?:우리집|이번공사|공정표)(?:은|는|에서|에서는|상)?)?"
    r"(?:왜)?목공(?:공사|작업)?(?:을|이|은|는)?(?:왜)?"
    r"(?:(?:강마루|마루|바닥|도배)(?:보다|전에))?(?:제일|가장)?먼저"
    r"(?:해요|하나요|하죠|하니|해|해야(?:해요|하나요|하죠)|"
    r"하는(?:건가요|거예요|이유(?:가)?(?:뭐예요|뭔가요|무엇인가요|알려주세요)?))"
)
_ORDER_TRADE = r"(?:목공|강마루|마루|바닥|도배)"
_WOOD_PAIR = re.compile(
    rf"{_ORDER_TRADE}(?:(?:이랑|랑|하고|과|와|및|,|·){_ORDER_TRADE}){{1,2}}"
    r"(?:은|는|이|가)?(?:공사|공정|작업)?(?:은|는|의)?"
    r"(?:(?:어떤순서로|무슨순서로)(?:진행해요|진행하나요|해요|하나요)|"
    r"순서(?:가|는|를)?(?:어떻게돼요|어떻게되나요|뭐예요|알려주세요)|"
    r"(?:뭐|무엇|어느쪽)부터(?:해요|하나요|해야해요|해야하나요))"
)


def wood_order_only(text, ctx, facts) -> Task | None:
    question = re.sub(r"\s+", "", text).rstrip("?!。.")
    first = _WOOD_FIRST.fullmatch(question)
    if not (first or _WOOD_PAIR.fullmatch(question)):
        return None
    trades = trades_in(text)
    if "mokgong" not in trades or not set(trades) <= {"mokgong", "floor", "dobae"}:
        return None
    # 일반 복수 공종 순서 상담은 기존 공종 분배·해석을 유지한다.
    if not first and not all(plan_blocks(facts, code) for code in trades):
        return None
    return Task(text=text, route="schedule", trades=trades, policy=[], ctx=ctx, facts=facts)


def wood_order(task: Task, kb: KB) -> Part:
    """실제 공정표 순서와 기존 공개 근거의 순서 원칙만 읽는다."""
    part = Part(route="schedule")
    sentences = []
    sources = []
    # 기존 공개 상담 자료: 마감의 기초(K136), 보이지 않는 공정→먼지→마감(K1360).
    for ref, text in (
        ("K136", "일반적으로 목공은 이후 마감의 기초가 되기 때문에 마감 공사 전에 끝내요."),
        (
            "K1360",
            (
                "모든 공사에서 목공이 첫 단계라는 뜻은 아니에요. 기본 공정 흐름은 "
                "배관 · 배선처럼 가려지는 작업 → 먼지 나는 공정 → 마감이에요."
            ),
        ),
    ):
        if (item := kb.ix.by_ref.get(ref)) is not None:
            sentences.append(Sentence(text=text, cites=[ref]))
            sources.append(
                {
                    "ref": ref,
                    "title": item.doc.title,
                    "kind": item.doc.kind,
                    "publisher": item.doc.pub,
                }
            )
            part.used_chunks.append(ref)
    if not sentences:
        part.unknown.append("목공을 앞에 두는 구체적인 이유는 확인하지 못했어요.")
    f = task.facts
    # 기존 계산 순서 규칙은 목공→도배에만 연결한다(바닥→도배는 v2 규칙과 다름).
    if "dobae" in task.trades or plan_blocks(f, "dobae"):
        ref = "rule:plan-order"
        rule = rules()[ref]
        sentences.append(
            Sentence(
                text="일반적인 공정표 기준으로 " + ORDER_RULES[("mokgong", "dobae")], cites=[ref]
            )
        )
        sources.append({"ref": ref, "title": rule["title"], "kind": "rule", "publisher": "믿집"})
        part.used_chunks.append(ref)
    if f and f.plan:
        sentences.extend(Sentence(text=line) for line in plan_order(f))
        sentences.extend(
            Sentence(text=templates.PLAN_NO_TRADE.format(ko=BY_CODE[code].ko))
            for code in task.trades
            if not plan_blocks(f, code)
        )
        part.cards.append(
            UiCard(kind="next_step", choices=[Choice(text="공정표 보기", action="plan")])
        )
    else:
        # 등록 공정표가 없는 일반 비교에서는 기존 바닥·도배 순서 근거를 그대로 쓴다.
        if {"floor", "dobae"} <= set(task.trades) and (item := kb.ix.by_ref.get("K840")):
            sentences.append(Sentence(text=ORDER_RULES[("dobae", "floor")], cites=["K840"]))
            sources.append(
                {
                    "ref": "K840",
                    "title": item.doc.title,
                    "kind": item.doc.kind,
                    "publisher": item.doc.pub,
                }
            )
            part.used_chunks.append("K840")
        sentences.append(Sentence(text="실제 공사 순서는 공사 범위와 현장 상태에 맞춰 정해요."))
    part.add(
        Section(
            title="[순서]",
            sentences=sentences,
            source="template",
            route="schedule",
            sources=sources,
        ),
        "\n".join(s.text for s in sentences),
    )
    return part


def _draft(part: Part, task: Task) -> list[str]:
    f = task.facts
    d = f.visit_draft if f else None
    md = templates.md
    if d and d.recommend and d.ranges:
        rec = d.recommend
        rng = next((r for r in d.ranges if r.vendor == rec.vendor), d.ranges[0])
        wish = md(d.basis_start) if d.basis_start else ""
        text = templates.DRAFT_AFTER.format(
            vendor_ga=templates.josa(rng.vendor, "이", "가"),
            range=f"{md(rng.start)}~{md(rng.end)}",
            wish=wish,
            day=md(rec.day),
        )
        part.calc.append(CalcBox(label="추천일", ref="visit_draft.recommend", note=rec.basis))
        part.cards.append(
            UiCard(
                kind="open_calendar",
                choices=[
                    Choice(
                        text=f"달력에서 {md(rec.day)} 고르기",
                        action="calendar",
                        value=rec.day.isoformat(),
                    )
                ],
            )
        )
        return [text, templates.DRAFT_RULE]
    if d and d.wish_start and d.wish_end:
        part.calc.append(
            CalcBox(
                label="실측 희망 기간",
                ref="visit_draft.window",
                note=f"{md(d.wish_start)} ~ {md(d.wish_end)}"
                + (f" · {d.formula}" if d.formula else ""),
            )
        )
        n = len(d.vendors)
        part.cards.append(
            UiCard(
                kind="visit_draft",
                title="실측 일정 요청 · 초안",
                draft=DraftCard(
                    wish_start=d.wish_start,
                    wish_end=d.wish_end,
                    vendors=d.vendors,
                    formula=d.formula,
                ),
                choices=[
                    Choice(
                        text=f"고른 {n}곳에 요청 보내기" if n else "요청서 열기",
                        action="visits_new",
                    )
                ],
            )
        )
        return [templates.DRAFT_BEFORE, templates.DRAFT_RULE]
    part.cards.append(
        UiCard(kind="open_calendar", choices=[Choice(text="달력 열기", action="calendar")])
    )
    return [templates.DRAFT_NO_WISH]


def _plan(part: Part, task: Task) -> list[str]:
    f = task.facts
    if f is None or f.plan is None:
        part.cards.append(UiCard(kind="next_step", choices=list(templates.NO_PROJECT_NEXT)))
        return [
            templates.PERIOD_NO_PROJECT
            if period_only(task.text, task.ctx, task.facts)
            else templates.PLAN_NONE
        ]
    # 공종을 물었으면 그 공종 날짜와 칸을 먼저 보인다
    asked = [c for c in task.trades if c in BY_CODE and c != "common"]
    out = [x for c in asked for x in plan_lines(f, c, days=True)]
    out += [
        templates.PLAN_NO_TRADE.format(ko=BY_CODE[c].ko) for c in asked if not plan_blocks(f, c)
    ]
    first = [b for c in asked for b in plan_blocks(f, c)]
    box = calc_box("plan.range", f)
    if box:
        part.calc.append(box)
    blocks = first + [b for b in f.plan.blocks if b not in first]
    part.calc += [plan_box(b) for b in blocks[:8]]
    order = plan_order(f) if ORDER.search(task.text) and not asked else []
    out = out or [*order, *plan_range(f)] or [templates.PLAN_READ]
    if CHANGE_Q.search(task.text):
        out.append(PLAN_CHANGE)
    part.cards.append(UiCard(kind="next_step", choices=[Choice(text="공정표 보기", action="plan")]))
    return out


def run(task: Task, kb: KB) -> Part:
    if (
        not task.slot
        and not task.policy
        and (order_task := wood_order_only(task.text, task.ctx, task.facts))
    ):
        return wood_order(order_task, kb)
    part = Part(route="schedule")
    visit = (
        bool(VISIT_Q.search(task.text))
        or task.ctx.view in VISIT_VIEWS
        or task.visit_target is not None
    )
    if period_only(task.text, task.ctx, task.facts) is not None:
        visit = False
    booked = _booked(task) if visit else None
    lines = booked if booked is not None else (_draft(part, task) if visit else _plan(part, task))
    filled = " ".join(c.note for c in part.calc) + " " + " ".join(lines)
    part.add(
        templates.section(lines, route="schedule"),
        "\n".join([*lines, filled, templates.ALLOWED]),
        calc_text=filled,
    )
    if booked is not None:
        part.vendor_request = ()
        return part
    # 순서 · 준비 질문이면 공통 카드를 덧붙인다(숫자 없음). 모름 문장은 붙이지 않는다
    if not visit and DATE_ONLY.search(task.text) and not AFTER.search(task.text):
        return part
    if not visit and ORDER.search(task.text) and plan_order(task.facts):
        return part  # 공종 하나의 작업 순서 카드는 붙이지 않는다
    how = knowledge(part, kb, task.text, trade=task.trades[0] if task.trades else None, route="schedule",
                    facts=task.facts, allow_extract=False)  # fmt: skip
    if how == "unknown":
        part.unknown = []
    return part


def period_only(text, ctx, facts) -> Task | None:
    """명확한 공사 일수 물음만 빠르게 읽고, 기술 · 날짜 · 복합 물음은 원래 경로에 둔다."""
    from app.agent.v3.specialists.floor.agent import WAIT

    if WAIT.search(text) or CHANGE_Q.search(text) or VISIT_Q.search(text):
        return None
    if not re.search(r"기간|며칠|몇\s*일|얼마나\s*걸", text):
        return None
    # 알려진 물음 표현과 공종을 제외하고 별도 요청이 남으면 분배를 보존한다.
    trades = list(trades_in(re.sub(r"며칠|몇\s*일", "", text)))
    rest = text
    for code in trades:
        rest = BY_CODE[code].pattern.sub("", rest)
    rest = re.sub(
        r"우리\s*집|전체|까는\s*데|깔면|하는\s*데|작업|공사|시공|기간|일하는\s*날|며칠|몇\s*일|얼마나|정도|걸리|걸려|걸릴|걸|예상|알려\s*(?:주|줘)|알려|하나요|인가요|이에요|예요|어요|나요|해요|세요|돼요|돼|하루|은|는|이|가|을|를|도|요|[\s?!.]",
        "",
        rest,
    )
    if rest:
        return None
    return Task(text=text, route="schedule", trades=trades, policy=["period"], ctx=ctx, facts=facts)

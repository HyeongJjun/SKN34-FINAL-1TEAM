"""공종 에이전트: 코드 한 벌 + 공종 설정(TradeSpec) 13개 (ADR agent-03).

- 정책 표시가 있으면 정해 둔 글 · 계산 상자를 먼저: 가격 · 기간(도배 · 목공은 계산 엔진, 10공종은 '아직 계산 안 함'),
  업체 · 제품 추천(기준만), 하자 판정(안 함 + 확인할 곳), 셀프(위험 공종은 전문 업체), 우리 집 상태(실측 때 확인).
- 그다음 카드 → 조각 문장 → 모름 (answer.knowledge).
- 도배 · 목공: 카드가 되묻는 칸(ask)이 아직 비어 있으면 하나만 되묻고, 칸 답이 오면 원래 질문 + 답으로 다시 찾는다.
- 하지 않는 일: 하자 판정, 브랜드 · 업체 추천, 10공종 금액, 다른 공종 부르기(필요하면 관문이 multi로 정함).
"""

import re

from app.agent.v3 import templates
from app.agent.v3.answer import (
    AFTER,
    DATE_ONLY,
    KB,
    TOTAL_Q,
    Part,
    Task,
    calc_box,
    drop_promise,
    knowledge,
    next_card,
    own_total,
    plan_blocks,
    plan_box,
    plan_lines,
    trade_name,
    use_card,
)
from app.agent.v3.schemas import AskSlot, Choice, UiCard
from app.agent.v3.specialists import registered
from app.agent.v3.trades import BY_CODE

# '도배 언제 해요?'. 정책 표시(period)에 없는 꼴이라 공정표에 이 공종 칸이 있을 때만 기간으로 본다
WHEN_ASK = re.compile(r"언제\s*(?:쯤\s*)?(?:해|하|시작|깔|붙|들어가)")
# 기본 정보를 넣으면 예상 공정표에 칸이 생기는 공종
PLAN_TRADES = frozenset({"dobae", "mokgong", "floor", "tile"})


def _names_line(text: str, facts, code: str) -> bool:
    """질문이 이 공종의 표준견적서 줄 하나를 가리키는지(house.shape가 줄 카드를 붙이는 것과 같은 고르기)."""
    from app.agent.v3.house import TRADE_WORD
    from app.agent.v3.quote_explain import match_line

    lines = [ln for ln in facts.standard.lines if ln.trade == code]
    return match_line(TRADE_WORD.sub(" ", text), lines) is not None


def primary(task: Task) -> str:
    return task.trades[0] if task.trades else "common"


def run(task: Task, kb: KB) -> Part:
    specialist = registered().get(primary(task))
    if specialist is not None and specialist.run is not None:
        return specialist.run(task, kb, _run_common)
    return _run_common(task, kb)


def _run_common(task: Task, kb: KB) -> Part:
    code = primary(task)
    spec = BY_CODE[code]
    part = Part(route="trade", trade=code)  # type: ignore[arg-type]
    facts = task.facts
    flags = set(task.policy)
    lines: list[str] = []
    ko = spec.ko
    told = False  # 날짜나 확인할 곳까지 이미 말했는지('실측 때 물어보세요' 꼬리를 뺄지)

    interpreted = kb.interpretations.get((code, task.search_text))
    nonprice = (
        code == "dobae"
        and task.ctx.mode == "llm"
        and getattr(interpreted, "price_requested", None) is False
    )
    if not nonprice and ("price" in flags or (spec.calc and TOTAL_Q.search(task.text))):
        if spec.calc and facts and facts.standard:
            # 여러 공종 견적이면 전체 합계 대신 이 공종 합계를 먼저 말한다
            # 줄 하나를 물으면 그 줄 카드가 보이니 합계 글을 첫 줄로 두지 않는다
            own = own_total(facts, code)
            if own is not None and not _names_line(task.text, facts, code):
                total = templates.won(own.total)
                lines.append(templates.TRADE_TOTAL.format(trade=trade_name(own, True), total=total))
            lines.append(templates.PRICE_DEEP[facts.standard.basis])
            box = calc_box(f"standard.trades.{code}" if own else "standard.total", facts)
            if box:
                part.calc.append(box)
        elif spec.calc:
            lines.append(templates.PRICE_DEEP_NO_PROJECT)
            part.cards.append(UiCard(kind="next_step", choices=list(templates.NO_PROJECT_NEXT)))
        elif code != "common":
            lines.append(templates.PRICE_KNOWLEDGE.format(ko=ko))
            told = True
    has_plan = bool(facts and facts.plan)
    on_plan = code != "common" and (spec.calc or code in PLAN_TRADES)
    asks_when = on_plan and WHEN_ASK.search(task.text) and not AFTER.search(task.text)
    dated: list[str] = []  # 공정표 날짜 글(공정표가 없으면 기본 정보 안내)
    if "period" in flags or asks_when:
        when = plan_lines(facts, code, days=True) if code != "common" else []
        if when:
            dated = when
            part.calc += [plan_box(b) for b in plan_blocks(facts, code)]
        elif on_plan and has_plan:
            dated = [templates.PLAN_NO_TRADE.format(ko=ko)]
        elif on_plan:
            dated = [templates.PERIOD_NO_PROJECT]
        elif code != "common":
            lines.append(templates.PERIOD_KNOWLEDGE.format(ko=ko))
            told = True
        lines += dated
        # '도배 끝나고 며칠 뒤에 …'는 날짜로 다 답하지 못해 확인할 곳을 남긴다
        told = told or (bool(dated) and not AFTER.search(task.text))
    if "vendor_reco" in flags:
        lines.append(templates.VENDOR_RECO)
        if spec.calc:
            part.cards.append(
                UiCard(kind="next_step", choices=[Choice(text="업체 보기", action="vendors")])
            )
    if "brand_reco" in flags:
        lines.append(templates.BRAND_RECO)
    if "defect_judgement" in flags:
        lines.append(templates.DEFECT)
    if "legal_case" in flags:
        lines.append(templates.OUT["legal"])
    if "diy" in flags and spec.risky_diy:
        lines.append(templates.DIY_RISKY.format(ko=ko))
    if "my_house" in flags and not ({"price", "period"} & flags):
        lines.append(templates.MY_HOUSE)
    if lines:
        part.add(
            templates.section(lines, title=f"[{ko}]", route="trade", trade=code),
            "\n".join([*lines, templates.ALLOWED]),
        )

    pick = next_card(kb, task.slot, task.value) if task.slot and task.value else None
    # 카드가 정해 둔 '고른 답 → 다음 카드'(상황별 안내)
    if pick is not None and pick.card is not None:
        use_card(part, kb, pick.card, route="trade", trade=code, facts=facts)  # type: ignore[arg-type]
        how = "card"
    elif pick is not None and pick.again:
        # 둘 다 고르거나 하나만 빼서 정할 수 없으면 남은 선택지로 다시 묻기(일반 검색으로 넘기지 않음)
        part.add(
            templates.section([templates.ASK_AGAIN], title=f"[{ko}]", route="trade", trade=code),
            templates.ASK_AGAIN,
        )
        part.ask = AskSlot(
            trade=code,  # type: ignore[arg-type]
            slot=task.slot,  # type: ignore[arg-type]
            question=templates.ASK_AGAIN,
            options=pick.again,
        )
        how = "ask"
    elif (
        dated
        and len(lines) == len(dated)
        and not AFTER.search(task.text)
        and (DATE_ONLY.search(task.text) if has_plan else WHEN_ASK.search(task.text))
    ):
        how = "plan"
    else:
        how = knowledge(
            part, kb, task.search_text, trade=code, route="trade", facts=facts, policy=task.policy
        )
    if task.slot and how != "ask":
        part.ask = None  # 한 칸은 한 번만 묻는다(되묻기 반복 막기). 정할 수 없을 때만 다시 물어요
    if how == "unknown" and lines:
        # 정책 글로 이미 답했으면 '모름'은 확인할 곳만. 날짜나 확인할 곳까지 말했으면 둘 다 빼요
        part.unknown = [] if told else [u for u in part.unknown if u != templates.UNKNOWN]
        drop_promise(part)
    if spec.calc and not any(c.kind == "next_step" for c in part.cards):
        stage = facts.stage if facts else None
        nxt = templates.NEXT.get(stage or "", []) if facts else templates.NO_PROJECT_NEXT
        if nxt:
            part.cards.append(UiCard(kind="next_step", choices=list(nxt)))
    return part

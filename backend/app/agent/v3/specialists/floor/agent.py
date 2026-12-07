"""바닥 상담 시작점.

- 기본 모드(LLM 꺼짐): run_common(규칙 기반 기본 응답)에 실측 때 볼 것을 더해요.
- LLM 모드: turn이 규칙 기반 기본 응답을 만든 뒤 run_llm을 불러 판단 루프(agent_loop)를 돌려요.
  실패하면 None을 돌려주고, turn은 기본 응답을 폴백으로 그대로 써요.
"""

from __future__ import annotations

import re
from dataclasses import replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.agent.v3.agent_loop import Result
    from app.agent.v3.answer import KB, Part, Task
    from app.agent.v3.specialists import TradeRunner

SURVEY = "집 상태는 직접 봐야 정확히 알 수 있어요. 실측 때 업체가 {items} 확인해요."


# 깐 뒤 기다리는 날수('며칠 뒤에 가구 놓아요')는 공사 기간이 아니라 자료가 답해요
WAIT = re.compile(
    r"보일러|난방|건조|말려|말리|마르|마를|굳|양생|환기|냄새"
    r"|(?:며칠|얼마|몇\s*일|언제)[^.?!]{0,8}(?:뒤|후|지나|있다|부터)[^.?!]{0,16}(?:밟|걸어|가구|입주|물걸레|왁스|청소)"
)
WORK_DAYS = re.compile(
    r"공사\s*(?:기간|일정)|시공\s*기간|(?:공사|시공|까는|깔)[^.?!]{0,10}(?:며칠|얼마나|몇\s*일)\s*걸"
)


def own_period(task: Task) -> Task:
    """공사 기간을 묻는 말이 아니면 기간 표시를 떼요(기간 고지가 붙고 자료의 기간이 빠지지 않게)."""
    text = task.search_text
    if "period" not in task.policy or not WAIT.search(text) or WORK_DAYS.search(text):
        return task
    return replace(task, policy=[p for p in task.policy if p != "period"])


def run(task: Task, kb: KB, run_common: TradeRunner) -> Part:
    task = own_period(task)
    return with_price(task, with_survey(run_common(task, kb)))


def with_price(task: Task, part: Part) -> Part:
    """금액 질문이면 '도배 · 목공만 계산' 글을 강마루 · 장판 계산 값으로 바꿔요."""
    from app.agent.v3 import templates
    from app.agent.v3.specialists.floor import price
    from app.agent.v3.trades import BY_CODE

    if not price.asked_price(task):
        return part
    return price.apply(task, part, templates.PRICE_KNOWLEDGE.format(ko=BY_CODE["floor"].ko))


def with_survey(part: Part) -> Part:
    """'우리 집 상태' 고지(MY_HOUSE)를 실측 때 업체가 보는 것(spec.survey)까지 말하는 글로 바꿔요."""
    from app.agent.v3 import templates
    from app.agent.v3.trades import BY_CODE

    items = templates.josa(", ".join(BY_CODE["floor"].survey), "을", "를")
    for sec in part.sections:
        for i, x in enumerate(sec.sentences if sec.source == "template" else []):
            if x.text == templates.MY_HOUSE:
                sec.sentences[i] = x.model_copy(update={"text": SURVEY.format(items=items)})
                return part
    return part


async def loop(task: Task, kb: KB, free: Part) -> Result:
    from app.agent.v3 import agent_desk, agent_loop
    from app.agent.v3.specialists.floor import desk

    return await agent_loop.run(task, kb, free, agent_desk.toolbox(desk.FLOOR))


def calculation_parts(task: Task) -> list[str]:
    """계산 요청과 다른 요청이 연결된 마디만 나눈다. 같은 계산의 자재 나열은 보존한다."""
    from app.agent.v3 import gate
    from app.agent.v3.policy import policy_of
    from app.agent.v3.specialists.floor import price
    from app.agent.v3.trades import BY_CODE

    def calculated(text: str) -> bool:
        sub = replace(task, text=text, asked="", policy=policy_of(text))
        return price.asked_price(sub) or "period" in sub.policy

    def technical_content(text: str) -> bool:
        # 공종명과 접속 조사만 남는 쪽은 독립적인 기술 요청이 아니다.
        rest = BY_CODE["floor"].pattern.sub("", text)
        return bool(gate.JOIN.sub("", rest).strip())

    parts = []
    for text in gate.parts_of(task.text):
        for join in gate.JOIN.finditer(text):
            # 쉼표(금액의 천 단위)와 어미 '고'(알고 싶어요)는 요청의 경계가 아니다.
            if join.group().strip() not in {"과", "와", "하고", "랑", "이랑", "및"}:
                continue
            if not (join.group()[-1].isspace() or text[join.end() :].startswith(" ")):
                continue
            left, right = text[: join.start()].strip(), text[join.end() :].strip()
            if not left or not right:
                continue
            left_calc, right_calc = calculated(left), calculated(right)
            if left_calc != right_calc and technical_content(right if left_calc else left):
                parts.extend((left, right))
                break
        else:
            parts.append(text)
    return parts


def technical_only(part: Part) -> Part:
    """기술 설명의 금액·면적 재해석을 빼고, 계산값은 원래 답에만 남긴다."""
    from app.v2 import guard

    def allowed(text: str) -> bool:
        return not (
            guard.HANGUL_MONEY.search(text)
            or guard.HANGUL_AREA.search(text)
            or any(
                (m.group(2) or "").replace(" ", "")
                in {"원", "만원", "천원", "억원", "만", "억", "㎡", "m²", "평"}
                for m in guard.NUM.finditer(text)
            )
        )

    sections = []
    for sec in part.sections:
        cleaned = sec.model_copy(
            update={
                "sentences": [x for x in sec.sentences if allowed(x.text)],
                **{
                    name: value if value is None or allowed(value.text) else None
                    for name in ("caution", "tip")
                    if (value := getattr(sec, name)) is not None
                },
            }
        )
        if cleaned.sentences or cleaned.caution or cleaned.tip:
            sections.append(cleaned)
    return replace(part, sections=sections, calc=[])


async def run_llm(task: Task, kb: KB, free: Part) -> Part | None:
    from app.agent.v3 import trade_agent
    from app.agent.v3.specialists import registered
    from app.agent.v3.specialists.floor import desk, price

    task = own_period(task)
    tile = registered().get("tile")
    if desk.tile_only(task) and tile is not None and tile.run_llm is not None:
        task = replace(task, trades=["tile", *(t for t in task.trades if t != "tile")])
        return await tile.run_llm(task, kb, trade_agent.run(task, kb))
    if price.asked_price(task) or "period" in task.policy:
        from app.agent.v3 import agent_loop, orchestrator, templates
        from app.agent.v3.policy import policy_of
        from app.agent.v3.trades import BY_CODE

        # 계산 질문은 고정하고, 같은 문장에 연결된 기술 물음도 별도 루프에 맡긴다.
        technical = []
        head = ""
        pieces = calculation_parts(task)
        if len(pieces) > 1:
            notes = []
            if price.asked_price(task):
                head = price.answer(task, {}).head
                notes = agent_loop.notices(without(free, head))
            for text in pieces:
                sub = replace(task, text=text, asked="", policy=policy_of(text))
                if price.asked_price(sub) or "period" in sub.policy:
                    continue
                if not BY_CODE["floor"].pattern.sub("", text).strip():
                    continue
                base = trade_agent.run(sub, kb)
                # 기술 루프에서도 계산 답에 붙는 고지를 알도록 하되 계산 첫 줄은 넘기지 않는다.
                missing = [note for note in notes if note not in agent_loop.notices(base)]
                if missing:
                    base = replace(
                        base,
                        sections=[*base.sections, templates.section(missing, trade="floor")],
                    )
                generated = (await loop(sub, kb, base)).part
                if generated is None:
                    from app.agent.schemas import FAILED_TEXT

                    technical.append(replace(base, sections=[], calc=[], unknown=[FAILED_TEXT]))
                else:
                    # 원래 계산 답의 고지는 merge에서 한 번만 붙인다.
                    for note in notes:
                        generated = without(generated, note)
                    technical.append(technical_only(generated))
        if technical:
            fixed = []
            for sec in free.sections:
                if sec.source not in ("template", "calc"):
                    continue
                amount = [x for x in sec.sentences if head and x.text == head]
                if sec.source == "template" and amount:
                    fixed.append(
                        sec.model_copy(
                            update={
                                "source": "calc",
                                "sentences": amount,
                                "caution": None,
                                "tip": None,
                            }
                        )
                    )
                    sec = sec.model_copy(
                        update={"sentences": [x for x in sec.sentences if x.text != head]}
                    )
                    if not (sec.sentences or sec.caution or sec.tip):
                        continue
                fixed.append(sec)
            return orchestrator.merge(
                [replace(free, sections=fixed), *technical], kb, asked=task.text
            )
        return free
    return (await loop(task, kb, free)).part


def without(part: Part, text: str) -> Part:
    """그 문장을 뺀 사본. 첫 줄 금액은 답 뒤 고지로 되풀이하지 않게 루프에 넘기지 않아요(원래 몫은 그대로)."""
    if not text:
        return part
    secs = [
        s.model_copy(update={"sentences": [x for x in s.sentences if x.text != text]})
        for s in part.sections
    ]
    return replace(part, sections=secs)

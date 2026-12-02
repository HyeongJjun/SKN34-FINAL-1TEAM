"""여러 조각 함께 부르기(LLM 사용일 때 multi). 오케스트레이터의 '부르기'만 대신하고 나누기 · 합치기는 그대로 쓴다.

- 동기 담당은 작업 스레드에서 돌린다(안에서 따로 LLM을 부르는 담당도 막히지 않게).
- 판단 루프가 있는 공종은 규칙 흐름 답을 바탕으로 루프를 돌고, 실패하면 그 조각만 규칙 흐름 답.
- 다른 조각이 답하는 공종을 맡겨 받은 답은 뺀다.
"""

import asyncio
import logging
from dataclasses import dataclass, field

from app.agent.v3 import agent_loop, orchestrator
from app.agent.v3.answer import KB, Part, Task
from app.agent.v3.specialists import registered

log = logging.getLogger(__name__)


@dataclass
class Done:
    part: Part
    names: list[str]
    failed: int
    looped: list[str] = field(default_factory=list)


def _loop_of(task: Task):
    sp = registered().get(task.trades[0]) if task.route == "trade" and task.trades else None
    if sp is None or sp.run_llm is None or (sp.takes is not None and not sp.takes(task)):
        return None
    return sp


async def _one(task: Task, kb: KB) -> tuple[Part, bool]:
    try:
        free = await asyncio.to_thread(orchestrator.AGENTS[task.route], task, kb)
    except Exception as e:  # noqa: BLE001 - 한 조각이 깨져도 나머지 조각은 답해요
        log.warning("조각 담당 오류: %s", type(e).__name__)
        return Part(route=task.route), False
    sp = _loop_of(task)
    if sp is None:
        return free, False
    try:
        new = await sp.run_llm(task, kb, free)
    except Exception as e:  # noqa: BLE001 - 루프가 깨지면 그 조각만 규칙 흐름 답
        log.warning("조각 판단 루프 오류: %s", type(e).__name__)
        new = None
    return (new, True) if new is not None else (free, False)


async def run(task: Task, kb: KB, tasks: list[Task], *, until: float | None = None) -> Done:
    """until: 한 턴 마감(이벤트 루프 시각)."""

    async def one(t: Task) -> tuple[Part, bool]:
        if until is not None:
            agent_loop.UNTIL.set(until)  # gather가 조각마다 문맥을 복사해 이 조각에만 걸린다
        return await _one(t, kb)

    got = await asyncio.gather(*(one(t) for t in tasks))
    owners = {t.trades[0] for t in tasks if t.route == "trade" and t.trades}
    parts: list[Part] = []
    looped: list[str] = []
    answered: set[tuple[str, str]] = set()
    for t, (p, loop) in zip(tasks, got, strict=True):
        if loop:
            own = p.trade or t.trades[0]
            if (own, t.text) in answered:
                continue  # 같은 담당이 같은 물음에 두 번 답했으면 하나만(욕실 → 타일 루프)
            answered.add((own, t.text))
            looped.append(own)
            p.sections = [s for s in p.sections if s.trade in (None, own) or s.trade not in owners]
        parts.append(p)
    failed = sum(1 for p in parts if not p.sections and not p.calc)
    names = [f"{t.route}:{t.trades[0] if t.trades else '-'}" for t in tasks]
    return Done(orchestrator.merge(parts, kb, asked=task.text), names, failed, looped)

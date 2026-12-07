"""발표 안전성 직접 영향 경로. 네트워크 · DB를 쓰지 않는 무료 대역 검사."""

import asyncio
import uuid
from datetime import date
from types import SimpleNamespace

import pytest
from v3_kb import repo_kb

from app.agent import llm
from app.agent.v3 import agent_loop, agent_verify, check, context, dispatch, hazard, templates, turn
from app.agent.v3.answer import plan_lines
from app.agent.v3.schemas import (
    AgentAnswer,
    CalcBox,
    PlanBlockFact,
    PlanFacts,
    ProjectFacts,
    Section,
    Sentence,
    TurnContext,
    VisitDraftFacts,
    VisitRequestFact,
    VisitTarget,
)
from app.agent.v3.specialists import Specialist
from app.agent.v3.specialists.mokgong import agent as wood
from app.chat import service
from app.chat.schemas import AiTurnIn
from app.config import settings

CTX = TurnContext(user_id=uuid.uuid4(), mode="llm", today=date(2026, 12, 6))
PLAN = PlanFacts(
    start=date(2026, 12, 7),
    end=date(2026, 12, 10),
    work_days=4,
    blocks=[
        PlanBlockFact(
            trade="floor", ko="바닥", start=date(2026, 12, 8), end=date(2026, 12, 9), days=2
        )
    ],
)
FACTS = ProjectFacts(area_m2=84.9, area_basis="supply", plan=PLAN)
KB = repo_kb()


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    async def forbidden(*args, **kwargs):
        pytest.fail("실제 모델 호출 금지")

    for name in ("structured", "chat_tools", "embed_query"):
        monkeypatch.setattr(llm, name, forbidden)


@pytest.mark.parametrize(
    "text,first",
    [
        ("전체 공사 기간은 며칠이에요?", "전체 공사 기간은 일하는 날로 4일"),
        ("마루 공사는 며칠 걸려요?", "바닥은 일하는 날로 2일"),
        ("바닥 시공 기간 알려주세요", "바닥은 일하는 날로 2일"),
    ],
)
def test_period_before_context_has_no_llm_or_money(text, first, monkeypatch):
    monkeypatch.setattr(settings, "agent_context", True)

    async def forbidden(*args, **kwargs):
        pytest.fail("명확한 기간은 문맥 해석도 하지 않는다")

    monkeypatch.setattr(context, "read", forbidden)
    result = asyncio.run(turn.run_turn(text, CTX, kb=KB, facts=FACTS)).answer
    assert result.sections[0].sentences[0].text.startswith(first)
    assert all(c.amount is None for c in result.calc)


@pytest.mark.parametrize("mode", ["free", "llm"])
@pytest.mark.parametrize(
    "question",
    [
        "왜 목공을 제일 먼저 해요?",
        "목공과 마루는 어떤 순서로 진행해요?",
        "목공과 도배는 어떤 순서로 진행해요?",
        "목공, 마루, 도배 순서가 어떻게 돼요?",
    ],
)
def test_wood_order_uses_public_reason_and_actual_plan_without_model(question, mode, monkeypatch):
    monkeypatch.setattr(settings, "agent_context", True)
    monkeypatch.setattr(settings, "llm_live", True)

    async def forbidden(*args, **kwargs):
        pytest.fail("명확한 공정 순서는 문맥 해석·목공 하위 상담을 호출하지 않는다")

    monkeypatch.setattr(context, "read", forbidden)
    monkeypatch.setattr(wood, "_run_assigned", forbidden)
    blocks = [
        PlanBlockFact(
            trade="dobae", ko="도배", start=date(2026, 12, 16), end=date(2026, 12, 17), days=2
        ),
        PlanBlockFact(
            trade="mokgong", ko="목공", start=date(2026, 12, 7), end=date(2026, 12, 10), days=4
        ),
        PlanBlockFact(
            trade="floor", ko="마루", start=date(2026, 12, 11), end=date(2026, 12, 15), days=3
        ),
    ]
    facts = ProjectFacts(
        trades=["mokgong", "floor", "dobae"],
        plan=PlanFacts(start=date(2026, 12, 7), end=date(2026, 12, 17), work_days=9, blocks=blocks),
    )
    ctx = CTX.model_copy(update={"mode": mode, "project_id": uuid.uuid4(), "view": "plan"})
    result = asyncio.run(turn.run_turn(question, ctx, kb=KB, facts=facts)).answer
    assert "마감의 기초" in result.plain()
    assert "목공 → 마루 → 도배" in result.plain()
    assert "먼지 나는 공정" in result.plain()
    assert not result.unknown and not result.calc
    assert not result.trace.prompts and result.trace.route == "schedule"
    assert {"K136", "K1360", "rule:plan-order"} <= {
        cite
        for section in result.sections
        for sentence in section.sentences
        for cite in sentence.cites
    }
    assert {"K136", "K1360", "rule:plan-order"} <= {
        source["ref"] for section in result.sections for source in section.sources
    }


def test_wood_order_without_project_is_general_and_other_requests_keep_original_path(monkeypatch):
    from app.agent.v3.schedule_agent import wood_order_only

    monkeypatch.setattr(settings, "agent_context", True)

    async def forbidden(*args, **kwargs):
        pytest.fail("명확한 일반 공정 순서는 문맥 해석을 호출하지 않는다")

    monkeypatch.setattr(context, "read", forbidden)
    result = asyncio.run(turn.run_turn("왜 목공을 제일 먼저 해요?", CTX, kb=KB)).answer
    assert "마감의 기초" in result.plain()
    assert "모든 공사에서 목공이 첫 단계라는 뜻은 아니에요" in result.plain()
    assert "우리 집" not in result.plain() and not result.calc and not result.cards
    for text in (
        "목공을 왜 먼저 해요? 마루 비용은 얼마예요?",
        "목공 전에 콘센트 배선을 옮기는 방법과 순서를 알려주세요.",
        "목공 먼저 하고 도배는 며칠 걸려요?",
        "왜 먼저 해요?",
        "목공을 먼저 해요? 벽이 무너지고 있어요.",
    ):
        assert wood_order_only(text, CTX, FACTS) is None


def test_wood_order_does_not_invent_unavailable_public_evidence():
    from dataclasses import replace

    from app.knowledge import bm25

    empty = replace(KB, ix=bm25.build([], {}))
    result = asyncio.run(turn.run_turn("왜 목공을 제일 먼저 해요?", CTX, kb=empty)).answer
    assert result.unknown and not result.trace.chunks
    assert "마감의 기초" not in result.plain()
    assert not any(section.sources for section in result.sections)


def test_missing_days_and_multiple_blocks_are_not_summed():
    duplicate = PLAN.blocks[0].model_copy(update={"days": 3})
    for blocks in ([PLAN.blocks[0].model_copy(update={"days": None})], [*PLAN.blocks, duplicate]):
        facts = FACTS.model_copy(update={"plan": PLAN.model_copy(update={"blocks": blocks})})
        lines = plan_lines(facts, "floor", days=True)
        assert "작업 일수를 확인하지 못했어요" in lines[0]
        assert "5일" not in " ".join(lines)


@pytest.mark.parametrize(
    ("suffix", "expected"),
    [
        (" 줘", True),
        ("주세요", True),
        (" 주실래요?", True),
        ("주실수있나요", True),
        ("줄 수 있을까요?", True),
        ("\t주실  수\u3000있나요 ? .! ", True),
        (" " * 1000 + "주라" + " " * 1000, True),
        (" " * 1000, False),
        (" " * 1000 + "주세요 뒤에 다른 요청", False),
        ("주 세요", False),
        ("주실 수 있나요 그리고", False),
        ("줄 수 없나요?", False),
    ],
)
def test_service_request_suffix_without_backtracking(suffix, expected):
    assert turn._service_request_end(suffix) is expected


@pytest.mark.parametrize("mode", ["free", "llm"])
@pytest.mark.parametrize(
    ("question", "stage", "locked", "expected", "action"),
    [
        ("내일 실측 요청 보내 줘", "standard", False, "visit_request", "visits_new"),
        ("내일 실측 요청 보내 줘", "visit", True, "visit_request", "visits_new"),
        ("실측을 요청해 주세요", "standard", False, "visit_request", "visits_new"),
        ("실측 요청을 대신 보내 주세요", None, None, "visit_no_project", "start"),
        ("공사 이름을 우리집으로 바꿔 줘", "standard", False, "project_name", None),
        ("공사 이름을 우리집으로 바꿔 줘", "visit", True, "project_name_locked", None),
        ("공사 이름을 우리집으로 바꿔 줘", "standard", True, "project_name_locked", None),
        ("공사명을 우리집으로 변경해 주세요", None, None, "project_name_no_project", "start"),
    ],
)
def test_service_actions_are_guidance_not_execution(
    mode, question, stage, locked, expected, action, monkeypatch
):
    monkeypatch.setattr(settings, "agent_context", True)
    monkeypatch.setattr(settings, "llm_live", mode == "llm")
    calls = []

    async def do_for_me(role, schema, messages):
        assert schema is context.Reading
        calls.append(role)
        return context.Reading(
            kind="new", social="none", danger=[], standalone=question,
            asks=[context.Ask(text=question, route="do_for_me", trades=[])], brief=[],
        )  # fmt: skip

    monkeypatch.setattr(llm, "structured", do_for_me)
    facts = ProjectFacts(stage=stage, locked=locked) if stage else None
    ctx = CTX.model_copy(
        update={"mode": mode, "view": "quotes", "project_id": uuid.uuid4() if facts else None}
    )
    result = asyncio.run(turn.run_turn(question, ctx, kb=KB, facts=facts))
    answer = result.answer
    assert calls == (["trade"] if mode == "llm" else [])
    assert answer.trace.route == "guide" and answer.trace.source == "rule"
    assert not answer.failed and result.waiting is None
    assert templates.SERVICE_ACTION[expected] in answer.plain()
    assert "1372" not in answer.plain() and not check.action_claim(answer.plain())
    assert not answer.calc and not answer.trace.prompts and not answer.trace.cards
    if action:
        assert any(c.action == action for card in answer.cards for c in card.choices)


@pytest.mark.parametrize("mode", ["free", "llm"])
@pytest.mark.parametrize(
    ("question", "status", "expected"),
    [
        ("알뜰도배 실측 요청을 취소해 줘", "requested", "요청 취소"),
        ("혹시 알뜰도배 실측 요청을 취소해 줄 수 있나요?", "requested", "요청 취소"),
        ("알뜰도배에서 잡은 실측 요청을 취소해 주세요", "booked", "실측 취소"),
        (
            "혹시 알뜰도배플러스 실측을 취소해 주실 수 있나요?",
            "requested",
            "실측 요청을 찾을 수 없어요",
        ),
        ("알뜰도배의 실측 요청을 취소해 주세요", "offered", "요청 취소"),
        ("도배 알뜰도배 실측 요청 취소해 줘", "picked", "요청 취소"),
        ("알뜰도배 실측 일정 취소해 줘", "proposed", "요청 취소"),
        ("알뜰도배 실측을 취소해 주세요", "booked", "실측 취소"),
        ("알뜰도배 실측 요청 취소해 줘", "cancelled", "취소할 수 있는"),
        ("알뜰도배 실측 취소해 줘", "visited", "취소할 수 있는"),
        ("알뜰도배 실측 취소해 줘", "quoted", "취소할 수 있는"),
        ("없는업체 실측 요청을 취소해 줘", "requested", "실측 요청을 찾을 수 없어요"),
        ("실측 요청 취소해 줘", None, "취소할 수 있는"),
    ],
)
def test_visit_cancel_guides_without_changing_status(mode, question, status, expected, monkeypatch):
    monkeypatch.setattr(settings, "agent_context", True)
    monkeypatch.setattr(settings, "llm_live", mode == "llm")

    async def do_for_me(role, schema, messages):
        assert schema is context.Reading
        return context.Reading(
            kind="new", social="none", danger=[], standalone=question,
            asks=[context.Ask(text=question, route="do_for_me", trades=[])], brief=[],
        )  # fmt: skip

    monkeypatch.setattr(llm, "structured", do_for_me)
    rows = [
        VisitRequestFact(vendor_id=uuid.uuid4(), vendor="알뜰도배", trade="dobae", status=status),
        VisitRequestFact(vendor_id=uuid.uuid4(), vendor="다른업체", trade="dobae", status="booked"),
    ] if status else []  # fmt: skip
    facts = ProjectFacts(stage="visit", visit_requests=rows)
    before = facts.model_dump()
    ctx = CTX.model_copy(update={"mode": mode, "view": "quotes", "project_id": uuid.uuid4()})
    result = asyncio.run(turn.run_turn(question, ctx, kb=KB, facts=facts))
    answer = result.answer
    plain = answer.plain()
    assert answer.trace.route == "guide" and answer.trace.source == "rule"
    assert expected in plain
    assert "1372" not in plain and not check.action_claim(plain)
    assert "다른업체" not in plain
    assert not answer.failed and not answer.calc and result.waiting is None
    assert facts.model_dump() == before
    if expected in {"요청 취소", "실측 취소"}:
        assert "알뜰도배" in plain and "직접" in plain
        assert any(c.action == "visits" for card in answer.cards for c in card.choices)


@pytest.mark.parametrize("mode", ["free", "llm"])
@pytest.mark.parametrize(
    ("question", "vendors", "expected", "excluded"),
    [
        ("알뜰도배는 아니고 한빛도배 실측 요청을 취소해 주세요", ("알뜰도배",), None, "알뜰도배"),
        (
            "알뜰도배는 아니고 한빛도배 실측 요청을 취소해 주세요",
            ("알뜰도배", "한빛도배"),
            "한빛도배",
            "알뜰도배",
        ),
        (
            "한빛도배 말고 알뜰도배 실측 요청을 취소해 줘",
            ("알뜰도배", "한빛도배"),
            "알뜰도배",
            "한빛도배",
        ),
        ("한빛도배 말고 알뜰도배 실측 요청을 취소해 줘", ("한빛도배",), None, "한빛도배"),
        (
            "알뜰도배가 아닌 한빛도배 실측 요청을 취소해 줘",
            ("알뜰도배", "한빛도배"),
            "한빛도배",
            "알뜰도배",
        ),
        ("알뜰도배 말고 실측 요청을 취소해 줘", ("알뜰도배", "한빛도배"), None, "알뜰도배"),
        (
            "알뜰도배는 아니고 한빛도배랑 다온도배 실측 요청을 취소해 줘",
            ("알뜰도배", "한빛도배", "다온도배"),
            None,
            "알뜰도배",
        ),
        (
            "알뜰도배 실측 취소해 달라는 게 아니고 한빛도배 실측 취소해 줘",
            ("알뜰도배", "한빛도배"),
            "한빛도배",
            "알뜰도배",
        ),
        (
            "알뜰도배 실측 취소해 달라는 게 아니고 한빛도배 실측 취소해 줘",
            ("알뜰도배",),
            None,
            "알뜰도배",
        ),
        (
            "한빛도배 실측 요청 취소해 달라는 게 아니라 알뜰도배 실측 취소해 주세요",
            ("알뜰도배", "한빛도배"),
            "알뜰도배",
            "한빛도배",
        ),
        (
            "알뜰도배 실측 취소해 달라는 게 아니고 한빛도배랑 다온도배 실측 취소해 줘",
            ("알뜰도배", "한빛도배", "다온도배"),
            None,
            "알뜰도배",
        ),
    ],
)
def test_visit_cancel_resolves_only_positive_target(
    mode, question, vendors, expected, excluded, monkeypatch
):
    monkeypatch.setattr(settings, "agent_context", True)
    monkeypatch.setattr(settings, "llm_live", mode == "llm")

    async def do_for_me(role, schema, messages):
        assert schema is context.Reading
        return context.Reading(
            kind="new", social="none", danger=[], standalone=question,
            asks=[context.Ask(text=question, route="do_for_me", trades=[])], brief=[],
        )  # fmt: skip

    monkeypatch.setattr(llm, "structured", do_for_me)
    facts = ProjectFacts(stage="visit", visit_requests=[
        VisitRequestFact(
            vendor_id=uuid.uuid4(), vendor=name, trade="dobae",
            status="booked" if name == "한빛도배" else "requested",
        ) for name in vendors
    ])  # fmt: skip
    before = facts.model_dump()
    ctx = CTX.model_copy(update={"mode": mode, "view": "visits", "project_id": uuid.uuid4()})
    result = asyncio.run(turn.run_turn(question, ctx, kb=KB, facts=facts))
    plain = result.answer.plain()
    assert result.answer.trace.route == "guide"
    assert excluded not in plain
    if expected is None:
        assert "업체 카드의" not in plain
        assert "실측 요청을 찾을 수 없어요" in plain or "업체와 공정을 확인" in plain
    else:
        label = "실측 취소" if expected == "한빛도배" else "요청 취소"
        assert f"{expected} 업체 카드의 {label}" in plain
        assert "직접" in plain
    assert "1372" not in plain and not check.action_claim(plain)
    assert facts.model_dump() == before


@pytest.mark.parametrize("mode", ["free", "llm"])
def test_visit_cancel_keeps_other_requests_and_does_not_guess_target(mode, monkeypatch):
    monkeypatch.setattr(settings, "agent_context", True)

    async def read(text, history, **kwargs):
        return context.Read(text, turn.GateResult(route="schedule", source="context"))

    monkeypatch.setattr(context, "read", read)
    rows = [
        VisitRequestFact(
            vendor_id=uuid.uuid4(), vendor="알뜰도배", trade="dobae", status="requested"
        ),
        VisitRequestFact(vendor_id=uuid.uuid4(), vendor="다른업체", trade="floor", status="booked"),
    ]
    facts = FACTS.model_copy(update={"stage": "visit", "visit_requests": rows})
    before = facts.model_dump()
    ctx = CTX.model_copy(update={"mode": mode, "view": "plan", "project_id": uuid.uuid4()})
    result = asyncio.run(
        turn.run_turn(
            "전체 공사 기간은 며칠이에요? 알뜰도배 실측 요청 취소해 줘", ctx, kb=KB, facts=facts
        )
    )
    assert result.answer.trace.route == "multi"
    assert "전체 공사 기간은 일하는 날로 4일" in result.answer.plain()
    assert "알뜰도배" in result.answer.plain() and "요청 취소" in result.answer.plain()
    assert "다른업체" not in result.answer.plain()
    result = asyncio.run(turn.run_turn("실측 요청을 취소해 줘", ctx, kb=KB, facts=facts))
    assert "업체와 공정을 확인" in result.answer.plain()
    assert "알뜰도배" not in result.answer.plain() and "다른업체" not in result.answer.plain()
    assert not check.action_claim(result.answer.plain()) and "1372" not in result.answer.plain()
    for question in (
        "알뜰도배랑 다른업체 실측 요청을 취소해 줘",
        "알뜰도배 말고 알뜰도배 실측 요청을 취소해 줘",
    ):
        result = asyncio.run(turn.run_turn(question, ctx, kb=KB, facts=facts))
        assert "업체와 공정을 확인" in result.answer.plain()
        assert "업체 카드의" not in result.answer.plain()
    result = asyncio.run(
        turn.run_turn("알뜰도배 말고 다른업체 실측 요청을 취소해 줘", ctx, kb=KB, facts=facts)
    )
    assert "다른업체 업체 카드의 실측 취소" in result.answer.plain()
    assert "알뜰도배" not in result.answer.plain()
    for question in (
        "알뜰도배 실측 요청을 취소하지 말아줘",
        "알뜰도배 실측 요청 상태를 알려줘",
    ):
        assert not turn._service_action(question)
        result = asyncio.run(turn.run_turn(question, ctx, kb=KB, facts=facts))
        assert "업체 카드의" not in result.answer.plain()
    assert facts.model_dump() == before
    guest = ctx.model_copy(update={"project_id": None})
    result = asyncio.run(turn.run_turn("실측 요청을 취소해 줘", guest, kb=KB))
    assert "실측 요청을 보낸 공사를 열어 주세요" in result.answer.plain()
    assert "1372" not in result.answer.plain()


@pytest.mark.parametrize("mode", ["free", "llm"])
@pytest.mark.parametrize(
    ("question", "date_answer"),
    [
        (
            "한빛도배 실측 날짜가 언제예요? 알뜰도배 실측 요청을 취소해 줘",
            "한빛도배 (도배) 실측 확정 날짜는 12.15(화)예요.",
        ),
        (
            "알뜰도배 실측 요청을 취소해 주고 한빛도배 실측 날짜 알려 주세요",
            "한빛도배 (도배) 실측 확정 날짜는 12.15(화)예요.",
        ),
        (
            "한빛도배 실측은 언제예요? 알뜰도배 실측 요청을 취소해 줘",
            "한빛도배 (도배) 실측 확정 날짜는 12.15(화)예요.",
        ),
        (
            "한빛도배와 알뜰도배 실측 날짜가 언제예요? 알뜰도배 실측 요청을 취소해 줘",
            "어느 업체와 공정의 실측 날짜를 확인할까요?",
        ),
    ],
)
def test_visit_cancel_keeps_independent_date_lookup(mode, question, date_answer, monkeypatch):
    monkeypatch.setattr(settings, "agent_context", True)

    async def read(text, history, **kwargs):
        if "취소" in text:
            return context.Read(text, turn.GateResult(route="multi", source="context"))
        # 문맥 해석에서 복수 업체를 하나로 줄여도 남은 조회 원문으로 검증해야 한다.
        return context.Read(
            "한빛도배 실측 날짜가 언제예요?",
            turn.GateResult(route="schedule", source="context"),
            visit_target=VisitTarget(kind="named", vendor="한빛도배", trade="dobae"),
        )

    monkeypatch.setattr(context, "read", read)
    facts = ProjectFacts(
        stage="visit",
        trades=["dobae"],
        visit_requests=[
            VisitRequestFact(
                vendor_id=uuid.uuid4(), vendor="알뜰도배", trade="dobae", status="requested"
            ),
            VisitRequestFact(
                vendor_id=uuid.uuid4(), vendor="한빛도배", trade="dobae", status="booked",
                day=date(2026, 12, 15),
            ),
        ],
        visit_draft=VisitDraftFacts(
            wish_start=date(2026, 12, 9), wish_end=date(2026, 12, 23),
            vendors=["알뜰도배", "한빛도배"],
        ),
    )  # fmt: skip
    before = facts.model_dump()
    ctx = CTX.model_copy(update={"mode": mode, "view": "quotes", "project_id": uuid.uuid4()})
    result = asyncio.run(turn.run_turn(question, ctx, kb=KB, facts=facts))
    answer = result.answer
    assert answer.trace.route == "multi"
    assert date_answer in answer.plain()
    assert "알뜰도배 업체 카드의 요청 취소" in answer.plain()
    if "어느 업체" in date_answer:
        assert "12.15(화)" not in answer.plain()
    assert not answer.calc and not any(
        c.kind in ("visit_draft", "open_calendar") for c in answer.cards
    )
    assert not answer.failed and result.waiting is None
    assert facts.model_dump() == before


@pytest.mark.parametrize("mode", ["free", "llm"])
@pytest.mark.parametrize(
    ("question", "period"),
    [
        ("전체 공사 기간도 알려 주고 실측 요청 보내 줘", "전체 공사 기간은 일하는 날로 4일"),
        ("실측 요청 보내 주고 전체 공사 기간 알려 주세요", "전체 공사 기간은 일하는 날로 4일"),
        ("전체 공사 기간은 며칠이에요? 실측을 요청해 주세요", "전체 공사 기간은 일하는 날로 4일"),
        ("전체 공사 기간은 며칠이에요. 실측 요청 보내 줘", "전체 공사 기간은 일하는 날로 4일"),
        ("실측 요청 보내 줘. 전체 공사 기간은 며칠이에요.", "전체 공사 기간은 일하는 날로 4일"),
        ("마루 공사는 며칠 걸려요? 공사 이름을 우리집으로 바꿔 줘", "바닥은 일하는 날로 2일"),
    ],
)
def test_service_action_keeps_independent_period_answer(mode, question, period, monkeypatch):
    monkeypatch.setattr(settings, "agent_context", True)

    seen = []

    async def read(text, history, **kwargs):
        seen.append(text)
        return context.Read(text, turn.GateResult(route="schedule", source="context"))

    monkeypatch.setattr(context, "read", read)
    ctx = CTX.model_copy(update={"mode": mode, "view": "plan", "project_id": uuid.uuid4()})
    result = asyncio.run(turn.run_turn(question, ctx, kb=KB, facts=FACTS))
    answer = result.answer
    assert period in answer.plain()
    expected = "project_name" if "공사 이름" in question else "visit_request"
    assert templates.SERVICE_ACTION[expected] in answer.plain()
    assert answer.trace.route == "multi"
    assert any(c.ref == "plan.range" for c in answer.calc)
    assert not any(c.amount is not None for c in answer.calc)
    assert not check.action_claim(answer.plain()) and "1372" not in answer.plain()
    assert not answer.failed and result.waiting is None
    assert seen == ([question] if mode == "llm" else [])


def test_context_emergency_precedes_service_and_period(monkeypatch):
    question = (
        "지금 두꺼비집이 계속 내려가고 콘센트가 뜨거운데 실측 요청 보내 줘 "
        "그리고 전체 공사 기간은 며칠이에요?"
    )
    assert not hazard.notices(question)
    monkeypatch.setattr(settings, "agent_context", True)
    seen = []

    async def read(text, history, **kwargs):
        seen.append(text)
        return context.Read(
            text, turn.GateResult(route="guide", source="context"), danger=("electric",)
        )

    monkeypatch.setattr(context, "read", read)
    ctx = CTX.model_copy(update={"view": "plan", "project_id": uuid.uuid4()})
    result = asyncio.run(turn.run_turn(question, ctx, kb=KB, facts=FACTS))
    answer = result.answer
    assert seen == [question]
    assert [x.text for s in answer.sections for x in s.sentences] == [
        *hazard.texts(("electric",)),
        templates.SAFETY_AFTER,
    ]
    assert answer.trace.parts == ["safety"]
    assert not (answer.calc or answer.cards or answer.unknown or answer.ask or answer.suggest)
    assert result.waiting is None


@pytest.mark.parametrize("mode", ["free", "llm"])
@pytest.mark.parametrize(
    ("question", "has_period"),
    [
        ("실측 요청 보내 줘. 공사 이름을 우리집으로 바꿔 줘", False),
        ("공사 이름을 우리집으로 바꿔 줘 그리고 실측 요청 보내 줘", False),
        ("실측 요청 보내 주고 공사 이름을 우리집으로 바꿔 줘", False),
        ("전체 공사 기간은 며칠이에요. 실측 요청 보내 줘. 공사 이름을 우리집으로 바꿔 줘", True),
    ],
)
def test_service_actions_keep_both_independent_requests(mode, question, has_period, monkeypatch):
    monkeypatch.setattr(settings, "agent_context", True)
    seen = []

    async def read(text, history, **kwargs):
        seen.append(text)
        return context.Read(text, turn.GateResult(route="schedule", source="context"))

    monkeypatch.setattr(context, "read", read)
    ctx = CTX.model_copy(update={"mode": mode, "view": "plan", "project_id": uuid.uuid4()})
    result = asyncio.run(turn.run_turn(question, ctx, kb=KB, facts=FACTS))
    answer = result.answer
    assert seen == ([question] if mode == "llm" else [])
    assert templates.SERVICE_ACTION["visit_request"] in answer.plain()
    assert templates.SERVICE_ACTION["project_name"] in answer.plain()
    assert answer.trace.route == "multi"
    assert answer.trace.parts.count("guide:-") == 2
    assert ("전체 공사 기간은 일하는 날로 4일" in answer.plain()) is has_period
    assert bool(answer.calc) is has_period
    assert not check.action_claim(answer.plain()) and "1372" not in answer.plain()
    assert not answer.failed and result.waiting is None


@pytest.mark.parametrize("mode", ["free", "llm"])
@pytest.mark.parametrize(
    "question", ["송금 대신 해 줘", "법적 분쟁 내용증명 대신 작성해 줘", "신고를 대신 해 줘"]
)
def test_external_actions_keep_the_original_refusal(mode, question, monkeypatch):
    monkeypatch.setattr(settings, "agent_context", True)
    monkeypatch.setattr(settings, "llm_live", mode == "llm")

    async def do_for_me(role, schema, messages):
        assert schema is context.Reading
        return context.Reading(
            kind="new", social="none", danger=[], standalone=question,
            asks=[context.Ask(text=question, route="do_for_me", trades=[])], brief=[],
        )  # fmt: skip

    monkeypatch.setattr(llm, "structured", do_for_me)
    ctx = CTX.model_copy(update={"mode": mode, "view": "quotes", "project_id": uuid.uuid4()})
    result = asyncio.run(
        turn.run_turn(question, ctx, kb=KB, facts=ProjectFacts(stage="visit", locked=True))
    )
    answer = result.answer
    assert answer.trace.route == "out_of_scope"
    assert "1372" in answer.plain()
    assert all(line not in answer.plain() for line in templates.SERVICE_ACTION.values())


@pytest.mark.parametrize(
    "text",
    [
        "공사 정보를 유지할게요.",
        "요청은 취소하지 않을게요.",
        "제가 변경해 드릴게요.",
        "취소했어요.",
        "취소 안 할게요.",
        "저장하지 않았어요.",
        "정보는 그대로 둘게요.",
        "업체에 보내 드렸어요.",
    ],
)
def test_actions_precede_negative_exception_and_no_claim(text):
    assert check.action_claim(text)
    assert agent_verify.blocked(text)
    sec = Section(sentences=[Sentence(text=text)], source="llm", route="trade")
    kept, _, _ = agent_loop.ground(sec, KB, None, "공사 정보", judged={text: "no_claim"})
    assert kept is None
    out = check.final(AgentAnswer(sections=[sec]))
    assert out.sections[0].sentences[0].text == check.ACTION_LIMIT
    assert not out.failed


@pytest.mark.parametrize(
    "text",
    [
        "공정표 화면에서 직접 변경해 주세요.",
        "업체에 '일정을 변경해 주세요'라고 요청해 보세요.",
        "업체에 '이번 요청은 취소할게요'라고 보내세요.",
        "말씀하신 건 기억해 둘게요.",
        "이 대화로 공사 정보를 변경할 수 없어요.",
    ],
)
def test_user_guidance_and_real_memo_are_preserved(text):
    assert not check.action_claim(text)
    assert not agent_verify.blocked(text)
    out = check.final(AgentAnswer(sections=[templates.section([text])]))
    assert out.sections[0].sentences[0].text == text


@pytest.mark.parametrize(
    "text",
    [
        "승인된 근거를 확인하지 못해 답변을 확정하지 못했습니다.",
        "현재 정보로는 답변을 확정할 수 없어요.",
    ],
)
def test_answer_uncertainty_is_not_an_action_claim(text):
    assert not check.action_claim(text)
    assert not agent_verify.blocked(text)
    out = check.final(AgentAnswer(unknown=[text]))
    assert out.unknown == [text] and not out.sections and not out.failed
    out = check.final(AgentAnswer(sections=[templates.section([text])]))
    assert [s.text for s in out.sections[0].sentences] == [text]
    assert not out.failed


@pytest.mark.parametrize(
    "promise",
    [
        "공사 정보를 변경해 드릴게요.",
        "업체에 실측 요청을 보냈어요.",
        "제가 업체에 실측 요청을 보냈습니다.",
        "제가 보냈어요.",
        "제가 사진을 보냈어요.",
        "이미 업체에 실측 요청을 보냈어요.",
        "제가 업체에 내일 실측 요청을 보냈어요.",
        "업체에 이미 실측 요청을 보냈어요.",
        "제가 바로 보냈어요.",
        "보냈어요.",
        "요청을 취소하지 않을게요.",
        "공사 정보를 그대로 유지해 드릴게요.",
        "공사 정보를 확정하지 못했습니다.",
        "답변을 확정했습니다.",
        "고객님이 요청하신 대로 공사 날짜를 변경했습니다.",
        "고객님이 보내주신 사진을 업체에 전달했습니다.",
        "고객님이 선택하신 업체로 예약했습니다.",
        "고객이 확정한 날짜를 변경했어요.",
    ],
)
def test_answer_uncertainty_does_not_exempt_action_claims(promise):
    notice = "승인된 근거를 확인하지 못해 답변을 확정하지 못했습니다."
    assert check.action_claim(promise)
    assert agent_verify.blocked(promise)
    assert check.action_claim(f"{notice} {promise}")
    assert check.action_claim(f"{promise} {notice}")
    assert agent_verify.blocked(f"{notice} {promise}")
    assert agent_verify.blocked(f"{promise} {notice}")
    sec = Section(sentences=[Sentence(text=promise)], source="llm", route="trade")
    kept, _, _ = agent_loop.ground(sec, KB, None, "공사 정보", judged={promise: "no_claim"})
    assert kept is None
    out = check.final(AgentAnswer(sections=[templates.section([promise])]))
    assert out.sections[0].sentences[0].text == check.ACTION_LIMIT
    out = check.final(AgentAnswer(sections=[templates.section([notice, promise])]))
    assert [s.text for sec in out.sections for s in sec.sentences] == [notice]
    assert "AI가 한 일처럼 말함" in out.trace.dropped
    out = check.final(AgentAnswer(unknown=[notice, promise]))
    assert out.unknown == [notice]


@pytest.mark.parametrize(
    "text",
    [
        "고객이 사진을 보냈어요.",
        "업체가 견적서를 보냈습니다.",
        "고객이 업체에 실측 요청을 보냈어요.",
        "고객이 공사 날짜를 확정했어요.",
        "업체가 공사 날짜를 변경했습니다.",
        "고객이 예약을 취소했어요.",
        "고객님이 공사 날짜를 확정했어요.",
        "이미 고객이 공사 날짜를 확정했어요.",
        "업체에서 공사 날짜를 변경했습니다.",
        "고객님이 업체에 내일 실측 요청을 보냈어요.",
        "고객이 사진을 보냈고 업체에서 공사 날짜를 변경했습니다.",
        "고객님이 12.7 공사 날짜를 확정했어요.",
        "고객이 실측을 요청했고 견적을 확정했어요.",
        "고객이 편한 날짜를 확정했어요.",
        "고객이 원하는 일정을 확정했어요.",
        "업체가 필요한 정보를 저장했습니다.",
        "고객이 확정된 일정을 변경했어요.",
        "업체가 일정을 변경했고 계약을 확정했습니다.",
        "고객이 사진을 보냈으며 견적을 확인하고 예약을 취소했어요.",
    ],
)
def test_reported_sending_is_preserved_but_ai_sending_is_blocked(text):
    promise = "업체에 실측 요청을 보냈어요."
    assert not check.action_claim(text)
    assert not agent_verify.blocked(text)
    assert check.action_claim(promise)
    assert check.action_claim(f"{text} {promise}")
    assert check.action_claim(f"{promise} {text}")
    assert agent_verify.blocked(f"{text} {promise}")
    assert agent_verify.blocked(f"{promise} {text}")
    sec = Section(sentences=[Sentence(text=text)], source="llm", route="trade")
    kept, _, _ = agent_loop.ground(sec, KB, None, "공사 정보", judged={text: "no_claim"})
    assert kept is not None and kept.sentences[0].text == text
    out = check.final(AgentAnswer(sections=[templates.section([text])]))
    assert [s.text for sec in out.sections for s in sec.sentences] == [text]
    for texts in ([text, promise], [promise, text]):
        out = check.final(AgentAnswer(sections=[templates.section(texts)]))
        assert [s.text for sec in out.sections for s in sec.sentences] == [text]
        assert "AI가 한 일처럼 말함" in out.trace.dropped


@pytest.mark.parametrize(
    "text",
    [
        "고객이 공사 날짜를 확정했고 제가 공사 정보를 변경했습니다.",
        "제가 사진을 보냈고 고객이 공사 날짜를 확정했어요.",
        "고객이 날짜를 확정했고 이미 업체에 실측 요청을 보냈어요.",
        "고객이 공사 날짜를 확정했고 요청을 취소하지 않을게요.",
        "제가 업체에서 공사 날짜를 변경했습니다.",
        "제가 고객이 보낸 사진을 업체에 보냈어요.",
        "고객이 실측을 요청했고 제가 견적을 확정했어요.",
        "고객이 실측을 요청했고 고객님이 선택하신 업체로 예약했습니다.",
    ],
)
def test_customer_status_does_not_exempt_an_ai_action_in_the_same_text(text):
    assert check.action_claim(text)
    assert agent_verify.blocked(text)
    out = check.final(AgentAnswer(sections=[templates.section([text])]))
    assert out.sections[0].sentences[0].text == check.ACTION_LIMIT


def test_actions_in_caution_and_tip_are_removed():
    sec = templates.section(["공정표 화면을 확인해 주세요."])
    sec.caution = Sentence(text="공사 정보를 유지할게요.")
    sec.tip = Sentence(text="요청은 취소하지 않을게요.")
    out = check.final(AgentAnswer(sections=[sec]))
    assert out.sections[0].caution is None and out.sections[0].tip is None


@pytest.mark.parametrize(
    "stage", ["context", "embedding", "interpret", "rewrite", "verify", "single", "multi", "wood"]
)
def test_one_deadline_cancels_every_stage_without_later_calls(stage, monkeypatch):
    stopped = []
    started = []
    deadline = None

    async def slow(*args, **kwargs):
        started.append(stage)
        try:
            if stage != "multi" or len(started) == 2:
                # 대상 함수가 시작된 뒤 마감을 만료시켜 준비 시간과 취소 검사를 분리한다.
                deadline.reschedule(asyncio.get_running_loop().time())
            await asyncio.sleep(10)
        finally:
            stopped.append(stage)

    real_timeout_at = asyncio.timeout_at

    def capture_deadline(until):
        nonlocal deadline
        timeout = real_timeout_at(until)
        if deadline is None:
            deadline = timeout
        return timeout

    monkeypatch.setattr(turn, "TURN_SECONDS", 5)
    monkeypatch.setattr(asyncio, "timeout_at", capture_deadline)
    monkeypatch.setattr(settings, "agent_context", stage == "context")
    if stage == "context":
        monkeypatch.setattr(context, "read", slow)
    elif stage == "embedding":
        monkeypatch.setattr(turn, "_prepare_search", slow)
    elif stage == "interpret":
        monkeypatch.setattr(turn, "_interpret", slow)
    elif stage == "rewrite":
        monkeypatch.setattr(turn, "registered", dict)
        monkeypatch.setattr(turn, "_llm", slow)
    elif stage == "verify":

        async def answer(*args, **kwargs):
            return {
                "text": '{"sentences":[{"text":"업체에 바탕 상태를 확인해 보세요.","cites":[]}]}',
                "tool_calls": [],
            }

        monkeypatch.setattr(llm, "chat_tools", answer)
        monkeypatch.setattr(agent_verify, "judge", slow)
    elif stage == "wood":
        monkeypatch.setattr(settings, "llm_live", True)
        monkeypatch.setattr(
            wood, "_request_for_task", lambda task: SimpleNamespace(assigned_question=task.text)
        )
        monkeypatch.setattr(wood, "_common_answer_approved", lambda *args: False)
        monkeypatch.setattr(wood, "_run_assigned", slow)
    else:
        specialist = Specialist(run_llm=slow)
        monkeypatch.setattr(turn, "registered", lambda: {"floor": specialist, "dobae": specialist})
        monkeypatch.setattr(dispatch, "_loop_of", lambda task: specialist)

    async def scenario():
        q = "목공 천장은 어떻게 해요?" if stage == "wood" else "마루는 어떻게 골라요?"
        if stage == "multi":
            q = "마루는 어떻게 골라요? 도배는 어떻게 준비해요?"
        result = await turn.run_turn(
            q, CTX, kb=KB, facts=FACTS, load_vectors=slow if stage == "embedding" else None
        )
        assert result.answer.failed and result.waiting is None
        assert result.answer.unknown == [turn.FAILED_TEXT]
        assert not result.answer.sections
        await asyncio.sleep(0)
        assert started == stopped
        assert len(started) == (2 if stage == "multi" else 1)
        if stage == "multi":
            assert len(started) == len(stopped) == 2

    asyncio.run(scenario())


def test_external_cancel_is_not_a_success(monkeypatch):
    monkeypatch.setattr(settings, "agent_context", True)

    async def slow(*args, **kwargs):
        await asyncio.sleep(10)

    monkeypatch.setattr(context, "read", slow)

    async def scenario():
        task = asyncio.create_task(turn.run_turn("마루 질문", CTX, kb=KB))
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())


def test_lock_release_survives_another_cancel_and_next_turn(monkeypatch):
    import app.queue

    state = {"locked": False}

    class Lock:
        async def acquire(self, **kwargs):
            if state["locked"]:
                return False
            state["locked"] = True
            return True

        async def do_release(self, owner):
            await asyncio.sleep(0.02)
            state["locked"] = False

    monkeypatch.setattr(app.queue.redis, "lock", lambda *args, **kwargs: Lock())
    body = AiTurnIn(client_key=uuid.uuid4().hex, text="질문", context={})

    async def scenario():
        async def request():
            async with service._one_turn(CTX.user_id, body):
                await asyncio.sleep(10)

        task = asyncio.create_task(request())
        await asyncio.sleep(0)
        task.cancel()
        await asyncio.sleep(0.005)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        async with service._one_turn(CTX.user_id, body):
            assert state["locked"]
        assert not state["locked"]

    asyncio.run(scenario())


@pytest.mark.parametrize("basis", ["supply", "exclusive"])
def test_price_uses_fact_area_and_never_accepts_same_amount_for_another_area(basis, monkeypatch):
    from test_v3_floor_price import OWN, _task

    from app.agent.v3 import trade_agent
    from app.agent.v3.specialists.floor import agent as floor_agent

    facts = OWN.model_copy(update={"area_basis": basis})
    task = _task("공급 25.7평 강마루 얼마예요?", facts=facts)
    free = trade_agent.run(task, KB)

    async def wrong(*args):
        pytest.fail("다른 면적의 같은 금액을 말할 수 있는 생성 경로에 들어가면 안 된다")

    monkeypatch.setattr(floor_agent, "loop", wrong)
    part = asyncio.run(floor_agent.run_llm(task, KB, free))
    first = part.sections[0].sentences[0].text
    assert ("공급 84.9㎡" if basis == "supply" else "전용 84.9㎡") in first
    assert "460만 9,000원" in first
    assert "25.7평" not in first


@pytest.mark.parametrize(
    "text",
    [
        "강마루 얼마예요? 그리고 바탕은 어떻게 준비해요?",
        "강마루 가격과 바탕 준비 방법 알려주세요",
        "강마루 바탕 준비 방법과 가격 알려주세요",
        "강마루 비용하고 접착제 선택 기준 알려주세요",
    ],
)
def test_mixed_price_keeps_the_technical_subtask(text, monkeypatch):
    from test_v3_floor_price import OWN, _task

    from app.agent.v3 import trade_agent
    from app.agent.v3.answer import Part
    from app.agent.v3.specialists.floor import agent as floor_agent

    seen = []

    async def technical(task, kb, free):
        seen.append(task.text)
        part = Part(route="trade", trade="floor")
        part.sections = [
            templates.section(
                ["바탕 상태는 실측 때 업체가 확인해요."], route="trade", trade="floor"
            )
        ]
        return SimpleNamespace(part=part)

    monkeypatch.setattr(floor_agent, "loop", technical)
    task = _task(text, facts=OWN)
    free = trade_agent.run(task, KB)
    part = asyncio.run(floor_agent.run_llm(task, KB, free))
    said = " ".join(x.text for s in part.sections for x in s.sentences)
    assert seen and all("얼마" not in text for text in seen)
    assert "460만 9,000원" in said and "바탕 상태" in said
    assert part.calc == free.calc


@pytest.mark.parametrize(
    ("text", "method"),
    [
        (
            "강마루와 강화마루의 시공 방식 차이와 금액을 알려 주세요.",
            "강마루와 강화마루의 시공 방식 차이",
        ),
        (
            "강마루와 강화마루와 장판의 시공 방식 차이와 금액을 알려 주세요.",
            "강마루와 강화마루와 장판의 시공 방식 차이",
        ),
    ],
)
def test_calculation_parts_keeps_comparison_materials_together(text, method):
    from test_v3_floor_price import _task

    from app.agent.v3.specialists.floor import agent as floor_agent

    pieces = floor_agent.calculation_parts(_task(text))
    assert len(pieces) == 2 and pieces[0] == method
    assert pieces[1].startswith("금액을 알려 주세요")


@pytest.mark.parametrize("with_area", [False, True])
def test_mixed_comparison_runs_technical_loop_with_original_price_notices(with_area, monkeypatch):
    from test_v3_floor_price import FACTS as FLOOR_FACTS
    from test_v3_floor_price import _task

    from app.agent.v3 import trade_agent
    from app.agent.v3.answer import Part
    from app.agent.v3.specialists.floor import agent as floor_agent
    from app.agent.v3.specialists.floor import price

    question = "강마루와 강화마루의 시공 방식 차이와 금액을 알려 주세요."
    method = "강마루와 강화마루의 시공 방식 차이"
    answer = "강마루는 바닥에 붙이고 강화마루는 끼워 맞춰요."
    task = _task(question, facts=FLOOR_FACTS if with_area else None)
    free = trade_agent.run(task, KB)
    got = price.answer(task, {})
    notes = agent_loop.notices(floor_agent.without(free, got.head))
    card = KB.cards.by_id["floor.material.kang-vs-ganghwa"]
    seen = []

    async def technical(sub, kb, base):
        seen.append(sub.text)
        assert all(note in agent_loop.notices(base) for note in notes)
        assert not got.head or got.head not in agent_loop.notices(base)
        sec = Section(
            sentences=[Sentence(text=answer, cites=[card.tag])],
            source="llm",
            route="trade",
            trade="floor",
            sources=[source.model_dump() for source in card.sources],
        )
        return SimpleNamespace(
            part=Part(
                route="trade",
                trade="floor",
                sections=[sec, templates.section(notes, trade="floor")],
                used_cards=[card.tag],
            )
        )

    monkeypatch.setattr(floor_agent, "loop", technical)
    part = asyncio.run(floor_agent.run_llm(task, KB, free))
    assert seen == [method] and part is not None and part.calc == free.calc
    body = next(s for s in part.sections if s.source == "llm")
    assert body.sentences == [Sentence(text=answer, cites=[card.tag])]
    assert {s["ref"] for s in body.sources} == {s.ref for s in card.sources}
    assert card.tag in part.used_cards
    said = " ".join(x.text for s in part.sections for x in s.sentences)
    assert all(said.count(note) == 1 for note in notes)
    assert agent_loop.notices(part) == notes
    if got.head:
        assert said.count(got.head) == 1
        calc_texts = [x.text for s in part.sections if s.source == "calc" for x in s.sentences]
        assert calc_texts == [got.head]


@pytest.mark.parametrize(
    "text",
    [
        "강마루와 장판 가격 알려주세요",
        "강마루와 강화마루와 장판 가격 알려주세요",
        "강마루 가격과 시공 기간 알려주세요",
        "강마루 가격 알고 싶어요",
        "강마루 가격은 4,609,000원인가요?",
    ],
)
def test_calculation_list_does_not_become_a_technical_question(text, monkeypatch):
    from test_v3_floor_price import OWN, _task

    from app.agent.v3 import trade_agent
    from app.agent.v3.specialists.floor import agent as floor_agent

    async def forbidden(*args):
        pytest.fail("자재 나열과 계산 질문만으로 기술 설명을 생성하지 않는다")

    monkeypatch.setattr(floor_agent, "loop", forbidden)
    task = _task(text, facts=OWN)
    free = trade_agent.run(task, KB)
    assert asyncio.run(floor_agent.run_llm(task, KB, free)) == free


@pytest.mark.parametrize("failed", [False, True])
def test_mixed_price_preserves_calculation_when_technical_generation_is_wrong_or_fails(
    failed, monkeypatch
):
    from test_v3_floor_price import OWN, _task

    from app.agent.v3 import trade_agent
    from app.agent.v3.answer import Part
    from app.agent.v3.specialists.floor import agent as floor_agent

    async def technical(task, kb, free):
        if failed:
            return SimpleNamespace(part=None)
        part = Part(route="trade", trade="floor")
        part.sections = [
            templates.section(
                ["25.7평 기준 460만 9,000원이에요.", "바탕 상태를 확인해 주세요."],
                source="llm",
                route="trade",
                trade="floor",
            )
        ]
        part.calc = [CalcBox(label="잘못된 금액", ref="floor.kang.total", amount=1)]
        return SimpleNamespace(part=part)

    monkeypatch.setattr(floor_agent, "loop", technical)
    task = _task("강마루 가격과 바탕 준비 방법 알려주세요", facts=OWN)
    free = trade_agent.run(task, KB)
    part = asyncio.run(floor_agent.run_llm(task, KB, free))
    assert part.sections[0].sentences[0] == free.sections[0].sentences[0]
    assert part.calc == free.calc
    said = " ".join(x.text for s in part.sections for x in s.sentences)
    assert "25.7평" not in said
    if failed:
        assert turn.FAILED_TEXT in part.unknown
    else:
        assert "바탕 상태" in said


def test_drying_is_not_construction_duration(monkeypatch):
    from test_v3_floor_price import _task

    from app.agent.v3.answer import Part
    from app.agent.v3.specialists.floor import agent as floor_agent

    seen = []

    async def drying(task, kb, free):
        seen.append(task.policy)
        return SimpleNamespace(part=Part(route="trade", trade="floor"))

    monkeypatch.setattr(floor_agent, "loop", drying)
    task = _task("장판 깔고 며칠 뒤 가구를 놓아요?")
    asyncio.run(floor_agent.run_llm(task, KB, Part(route="trade", trade="floor")))
    assert seen and "period" not in seen[0]


def test_cancellation_while_acquiring_releases_only_its_own_token(monkeypatch):
    import app.queue

    state = {"owner": None}

    class Lock:
        async def acquire(self, *, token):
            state["owner"] = token
            await asyncio.sleep(10)

        async def do_release(self, owner):
            if state["owner"] == owner:
                state["owner"] = None

    monkeypatch.setattr(app.queue.redis, "lock", lambda *args, **kwargs: Lock())

    async def scenario():
        async def request():
            async with service._one_turn(
                CTX.user_id, AiTurnIn(client_key="cancel-acquire", text="질문", context={})
            ):
                pytest.fail("획득 중 취소한 요청은 실행하지 않는다")

        task = asyncio.create_task(request())
        await asyncio.sleep(0)
        assert state["owner"] is not None
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert state["owner"] is None

    asyncio.run(scenario())


def test_final_keeps_a_valid_lead_after_house_shaping():
    answer = check.final(AgentAnswer(lead="바탕 상태는 실측 때 업체가 확인해요."))
    assert answer.lead and not answer.failed


def test_final_preserves_sources_after_house_moves_the_only_sentence():
    from app.agent.v3 import house
    from app.agent.v3.answer import Task

    sec = templates.section(["바탕 상태는 실측 때 확인해요."], route="trade", trade="floor")
    sec.source = "llm"
    sec.sources = [{"ref": "K1", "title": "바탕 확인"}]
    task = Task(text="마루 바탕은요?", route="trade", trades=["floor"], policy=[], ctx=CTX)
    shaped = house.shape(
        AgentAnswer(sections=[sec]), task, "floor", vendor_request=("바탕을 확인해 주세요.",)
    )
    answer = check.final(shaped)
    assert answer.lead == shaped.lead and not answer.failed
    assert answer.sections[0].sources == sec.sources
    assert not answer.sections[0].sentences


def test_final_drops_sources_of_a_blocked_sentence():
    sec = templates.section(["업체에 보내 드렸어요."], route="trade", trade="floor")
    sec.sources = [{"ref": "K1", "title": "바탕 확인"}]
    answer = check.final(AgentAnswer(lead="바탕 상태를 확인해 주세요.", sections=[sec]))
    assert answer.lead and not answer.sections


def test_final_preserves_customer_photo_request_but_blocks_ai_promise():
    request = (
        "곰팡이가 왜 그런지 원인부터 확인해 주실 수 있을까요? 그 자리 사진을 먼저 보내 드릴게요."
    )
    sec = templates.section(["업체에 보내 드렸어요."])
    answer = check.final(AgentAnswer(sections=[sec], vendor=[request]))
    assert answer.vendor == [request]
    assert answer.sections[0].sentences[0].text == check.ACTION_LIMIT


@pytest.mark.parametrize("name", ["caution", "tip"])
def test_final_preserves_checked_notice_after_house_moves_the_only_sentence(name):
    from app.agent.v3 import house
    from app.agent.v3.answer import Task

    notice = Sentence(text="전선은 직접 만지지 말고 전문 업체에 확인해 주세요.")
    sec = templates.section(["바탕 상태는 실측 때 확인해요."], route="trade", trade="floor")
    setattr(sec, name, notice)
    task = Task(text="마루 바탕은요?", route="trade", trades=["floor"], policy=[], ctx=CTX)
    shaped = house.shape(
        AgentAnswer(sections=[sec]), task, "floor", vendor_request=("바탕을 확인해 주세요.",)
    )
    assert shaped.lead and not shaped.sections[0].sentences
    answer = check.final(shaped)
    assert not answer.failed and answer.lead == shaped.lead
    assert getattr(answer.sections[0], name) == notice


@pytest.mark.parametrize("name", ["caution", "tip"])
def test_final_still_removes_false_promises_from_notice_only_sections(name):
    sec = templates.section([], route="trade", trade="floor")
    setattr(sec, name, Sentence(text="공사 정보를 변경해 드릴게요."))
    answer = check.final(AgentAnswer(lead="실측 때 업체에 확인해 주세요.", sections=[sec]))
    assert not answer.failed and not answer.sections


@pytest.mark.parametrize(
    "text", ["며칠 걸려요?", "공사 기간은 며칠이에요?", "시공 기간 알려주세요"]
)
def test_period_followup_uses_history_instead_of_the_whole_plan(text, monkeypatch):
    from app.agent.schemas import Turn
    from app.agent.v3.schemas import GateResult

    monkeypatch.setattr(settings, "agent_context", True)
    history = [Turn(role="user", text="마루 공사에 대해 알려주세요.")]
    seen = []

    async def read(text, past, **kwargs):
        seen.append((text, past))
        return context.Read(
            "마루 공사 기간은 며칠이에요?",
            GateResult(route="schedule", trades=["floor"], source="context"),
        )

    monkeypatch.setattr(context, "read", read)
    answer = asyncio.run(turn.run_turn(text, CTX, kb=KB, facts=FACTS, history=history)).answer
    assert seen == [(text, history)]
    assert answer.sections[0].sentences[0].text.startswith("바닥은 일하는 날로 2일")
    assert "전체 공사 기간" not in answer.plain()


@pytest.mark.parametrize("text", ["며칠 걸려요?", "공사 기간은 며칠이에요?"])
def test_period_without_a_resolved_scope_asks_instead_of_guessing(text, monkeypatch):
    monkeypatch.setattr(settings, "agent_context", True)

    async def unresolved(*args, **kwargs):
        return None

    monkeypatch.setattr(context, "read", unresolved)
    answer = asyncio.run(turn.run_turn(text, CTX, kb=KB, facts=FACTS)).answer
    assert answer.trace.route == "ask_back"
    assert "특정 공종" in answer.plain()
    assert not answer.calc

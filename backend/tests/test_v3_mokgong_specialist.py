from __future__ import annotations

import asyncio
from datetime import date
from types import SimpleNamespace
from uuid import uuid4

import pytest
from v3_kb import repo_kb

from app.agent.schemas import Turn
from app.agent.v3 import context, dispatch, gate, llm_mode, orchestrator, trade_agent, turn
from app.agent.v3.answer import Part, Task
from app.agent.v3.schemas import GateResult, ProjectFacts, Section, Sentence, TurnContext
from app.agent.v3.specialists import Specialist, registered
from app.agent.v3.specialists.mokgong import agent
from app.agent.v3.turn import run_turn
from app.config import settings

QUESTION = "목공 자재를 고를 때 무엇을 확인해야 하나요?"
MULTI_TRADE_CASES = (
    (
        "목공하고 도배도 같이 진행하려고 합니다. 공정 순서를 알려주세요.",
        "목공하고\n같이 진행하려고 합니다. 공정 순서를 알려주세요.",
    ),
    (
        "몰딩 바꾸고 도배도 새로 하려는데 순서가 어떻게 돼요?",
        "몰딩 바꾸고\n새로 하려는데 순서가 어떻게 돼요?",
    ),
)
MULTI_TRADE_QUESTIONS = tuple(question for question, _ in MULTI_TRADE_CASES)


def _context() -> TurnContext:
    return TurnContext(user_id=uuid4(), today=date(2026, 12, 1), mode="llm")


def _task() -> Task:
    return Task(
        text=QUESTION,
        route="trade",
        trades=["mokgong"],
        policy=[],
        ctx=_context(),
        asked=QUESTION,
    )


def _multi_trade_tasks(monkeypatch: pytest.MonkeyPatch, question: str) -> list[Task]:
    monkeypatch.setattr(gate.clf, "probs", lambda _text: {"trade": 0.99})
    routed = gate.gate(question)
    assert routed.route == "multi"
    assert set(routed.trades) == {"mokgong", "dobae"}
    root = Task(
        text=question,
        route=routed.route,
        trades=routed.trades,
        policy=routed.policy,
        ctx=_context(),
    )
    return orchestrator.split(root)


def test_wood_electric_temporal_order_keeps_exact_original_request_spans(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    question = "목공 공사 전에 콘센트 배선을 옮기는 방법과 작업 순서를 알려주세요."
    monkeypatch.setattr(gate.clf, "probs", lambda _text: {"schedule": 0.99})
    routed = gate.gate(question, view="thread", has_project=False)
    assert routed.route == "multi"

    root = Task(
        text=question,
        route=routed.route,
        trades=routed.trades,
        policy=routed.policy,
        ctx=_context(),
    )
    tasks = orchestrator.split(root)
    wood = next(task for task in tasks if task.trades == ["mokgong"])
    electric = next(task for task in tasks if task.trades == ["electric"])

    assert wood.text == "목공 공사 전에\n작업 순서를 알려주세요."
    assert wood.source_question == question
    assert wood.source_spans == (
        (0, 8, "목공 공사 전에"),
        (25, 38, "작업 순서를 알려주세요."),
    )
    assert all(question[start:end] == quote for start, end, quote in wood.source_spans)
    assert not any(token in wood.text for token in ("콘센트", "배선", "옮기는", "을 옮"))

    request = agent._request_for_task(wood)
    assert request.assigned_question == wood.text
    assert "함께 언급된 공종 문맥: 전기 · 조명" in request.context.context_conditions
    assert electric.text == "콘센트 배선을 옮기는 방법과 작업 순서를 알려주세요."
    assert electric.text == question[9:]


def test_wood_electric_temporal_focus_does_not_change_other_trade_pairs():
    question = "창호 공사 전에 도배 작업 순서를 알려주세요."
    assert orchestrator._focus_source_spans(question, "dobae", ["window", "dobae"]) == [
        (0, len(question))
    ]


@pytest.mark.parametrize(("question", "expected_assigned"), MULTI_TRADE_CASES)
def test_multi_trade_mokgong_request_uses_exact_original_spans(
    monkeypatch: pytest.MonkeyPatch, question: str, expected_assigned: str
) -> None:
    from app.agent.v3.specialists.mokgong.engine import subordinate

    tasks = _multi_trade_tasks(monkeypatch, question)
    wood = next(task for task in tasks if task.trades == ["mokgong"])
    dobae = next(task for task in tasks if task.trades == ["dobae"])

    request = agent._request_for_task(wood)

    assert request.root_question == question
    assert request.assigned_question == expected_assigned
    assert request.assigned_question == wood.text
    assert "도배" not in request.assigned_question
    assert "도 같이" not in request.assigned_question
    assert "도 새로" not in request.assigned_question
    assert dobae.source_spans is None
    assert dobae.text == orchestrator.focus(question, "dobae", ["mokgong", "dobae"])
    assert len(request.request_spans) == 2
    for span in request.request_spans:
        assert request.root_question[span.start_offset : span.end_offset] == span.quote
    prepared = asyncio.run(subordinate.prepare_assigned_wood(request))
    assert prepared.request.question == request.assigned_question


def test_wood_span_fallback_rejects_reconstructed_noncontiguous_text() -> None:
    with pytest.raises(ValueError, match="assigned_wood_request_source_spans_required"):
        agent._span_offsets(
            "목공하고 도배도 같이 진행하려고 합니다. 공정 순서를 알려주세요.",
            "목공하고 같이 진행하려고 합니다. 공정 순서를 알려주세요.",
        )


@pytest.mark.parametrize("question", MULTI_TRADE_QUESTIONS)
def test_live_multi_trade_mokgong_branch_keeps_no_evidence_abstention(
    monkeypatch: pytest.MonkeyPatch, question: str
) -> None:
    from app.agent.v3.specialists.mokgong.engine import subordinate

    tasks = _multi_trade_tasks(monkeypatch, question)
    wood = next(task for task in tasks if task.trades == ["mokgong"])
    runtime = SimpleNamespace(kb=object(), model=object(), search=object(), options=object())
    prepared = object()
    calls = {}
    no_evidence = "승인된 근거를 확인하지 못해 답변을 확정하지 못했습니다."
    monkeypatch.setattr(settings, "llm_live", True)
    monkeypatch.setattr(agent, "_build_runtime", lambda: runtime)

    async def prepare(request, **_kwargs):
        calls["request"] = request
        return prepared

    async def consult(received, **_kwargs):
        assert received is prepared
        return SimpleNamespace(
            status="no_evidence",
            answer=no_evidence,
            claims=[],
            sources=[],
            notices=[],
        )

    monkeypatch.setattr(subordinate, "prepare_assigned_wood", prepare)
    monkeypatch.setattr(subordinate, "consult_assigned_wood", consult)

    part = asyncio.run(
        agent.run_llm(
            wood,
            repo_kb(),
            Part(route="trade", trade="mokgong"),
        )
    )

    assert calls["request"].assigned_question == wood.text
    assert part.sections == []
    assert part.unknown == [no_evidence]


def test_orchestrator_routes_mokgong_to_registered_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    task = _task()
    kb = repo_kb()
    reached = []
    evidence_id = "claim:mokgong.prep.base-condition@1:answer:0"
    expected = Part(
        route="trade",
        trade="mokgong",
        sections=[
            Section(
                title="[목공]",
                source="llm",
                route="trade",
                trade="mokgong",
                sentences=[Sentence(text="검토된 목공 답변입니다. [근거 1]", cites=[evidence_id])],
                sources=[{"ref": evidence_id, "title": "목공 바탕 상태 확인"}],
            )
        ],
    )
    request = SimpleNamespace(
        assigned_trade="mokgong",
        root_question=QUESTION,
        assigned_question=QUESTION,
    )
    monkeypatch.setattr(settings, "llm_live", True)
    monkeypatch.setattr(agent, "_request_for_task", lambda _task: request)

    async def run_assigned(received):
        reached.append(received)
        return expected

    monkeypatch.setattr(agent, "_run_assigned", run_assigned)

    assert orchestrator.AGENTS["trade"] is trade_agent.run
    assert registered()["mokgong"].run is agent.run
    done = asyncio.run(dispatch.run(task, kb, tasks=[task]))
    part, names, failed = done.part, done.names, done.failed

    assert reached == [request]
    assert part.sections[0].sentences[0].cites == [evidence_id]
    assert part.sections[0].sources[0]["ref"] == evidence_id
    assert names == ["trade:mokgong"]
    assert failed == 0


@pytest.mark.parametrize(
    ("question", "expected_card"),
    [
        ("천장 평탄화는 어떤 상태면 안 해도 괜찮아요?", "mokgong.method.ceiling-flattening"),
        ("천장 평탄화는 견적서에 어떻게 적혀요?", "mokgong.price.quote-units"),
        ("방문을 교체할 때 문틀과 문선은 어떻게 다른가요?", "mokgong.term.door-frame-casing"),
    ],
)
def test_free_turn_card_matches_mokgong_question_goal(
    monkeypatch: pytest.MonkeyPatch, question: str, expected_card: str
) -> None:
    monkeypatch.setattr(settings, "llm_live", False)
    ctx = TurnContext(user_id=uuid4(), today=date(2026, 12, 1), mode="free")
    answer = asyncio.run(run_turn(question, ctx, kb=repo_kb())).answer
    assert any(c.startswith(f"card:{expected_card}@") for c in answer.trace.cards)
    if expected_card == "mokgong.method.ceiling-flattening":
        assert "card:mokgong.price.quote-units@2" not in answer.trace.cards
    if expected_card == "mokgong.term.door-frame-casing":
        section = next(s for s in answer.sections if s.source == "card")
        assert "문틀" in answer.lead
        assert any("문선" in sentence.text for sentence in section.sentences)
        assert {"K914", "K178", "K5032"} <= {source["ref"] for source in section.sources}


@pytest.mark.parametrize("status", ["complete", "partial"])
def test_public_part_preserves_source_citation_and_notice(status: str) -> None:
    claim_text = "몰딩 규격은 현장 치수를 확인한 뒤 정해야 합니다."
    evidence_id = "claim:mokgong.prep.base-condition@1:answer:0"
    notice = "습기와 들뜸 여부를 실측 때 확인하세요."
    claim = SimpleNamespace(text=claim_text, evidence_ids=[evidence_id])
    source = SimpleNamespace(
        id=evidence_id,
        title="목공 바탕 상태 확인",
        source_type="reviewed_claim",
        authority="검토 카드",
        stable_rid="card:mokgong.prep.base-condition@1:answer:0",
        source_sha="source-sha",
        doc_id="mokgong-prep",
        edition="2026",
        section="시공 전 확인",
        applicability="목공 바탕 상태",
    )
    output = SimpleNamespace(
        status=status,
        answer=f"{claim_text} [근거 1]",
        claims=[claim],
        sources=[source],
        notices=[notice, notice],
    )

    part = agent._public_part(output)

    assert len(part.sections) == 1
    section = part.sections[0]
    assert [sentence.text for sentence in section.sentences] == [
        f"{claim_text} [근거 1]",
        notice,
    ]
    assert section.sentences[0].cites == [evidence_id]
    assert section.sentences[1].cites == []
    assert section.sources[0]["ref"] == evidence_id
    assert section.sources[0]["applicability"] == "목공 바탕 상태"
    assert part.used_chunks == [evidence_id]


def test_public_part_keeps_no_evidence_as_abstention() -> None:
    answer = "승인된 근거를 확인하지 못해 답변을 확정하지 못했습니다."
    output = SimpleNamespace(status="no_evidence", answer=answer, claims=[], sources=[])

    part = agent._public_part(output)

    assert part.sections == []
    assert part.unknown == [answer]
    assert part.used_chunks == []


MOLDING_CHOICE = "몰딩 상태가 좋으면 도배할 때 꼭 교체해야 하나요?"
MOLDING_CHOICE_EXPLICIT = "몰딩 상태가 좋은데 도배만 다시 하면 몰딩도 교체해야 하나요?"
MOLDING_CHOICE_REWRITTEN = "몰딩 상태가 좋고 도배만 다시 하려는데 몰딩도 꼭 교체해야 하나요?"


@pytest.mark.parametrize("gap", ["", " ", " \t\n\u3000" * 25000])
def test_molding_wallpaper_choice_whitespace_and_followup(gap):
    question = gap + gap.join(MOLDING_CHOICE_EXPLICIT.split()) + gap
    followup = gap.join(("그럼", "꼭", "교체해야", "하나요?"))
    assert agent.molding_wallpaper_choice(question)
    assert agent.molding_wallpaper_match(followup)
    assert not agent.molding_wallpaper_choice(followup)
    assert not agent.molding_wallpaper_match(question + "별도 질문")
    assert not agent.molding_wallpaper_match(followup + gap + "별도 질문")


def test_molding_choice_uses_explicit_target_in_resolved_question():
    assert agent.molding_wallpaper_choice(MOLDING_CHOICE_REWRITTEN)
    assert not agent.molding_wallpaper_choice(
        "도배만 다시 하는 방법을 알려 주고 몰딩도 꼭 교체해야 하나요?"
    )
    assert not agent.molding_wallpaper_choice(MOLDING_CHOICE_REWRITTEN + " 도배 방법도 알려주세요.")
    assert not agent.molding_wallpaper_choice(
        "몰딩 상태가 좋고 도배만 다시 하려는데 문틀도 꼭 교체해야 하나요?"
    )


def test_resolved_molding_request_does_not_merge_distinct_dobae_ask():
    molding = context.Ask(text=MOLDING_CHOICE_REWRITTEN, route="trade", trades=["mokgong"])
    wallpaper = context.Ask(text="도배 시공 방법도 알려주세요.", route="trade", trades=["dobae"])
    assert turn._one_molding_request((molding,))
    assert not turn._one_molding_request((molding, wallpaper))


@pytest.mark.parametrize("has_project", [False, True])
@pytest.mark.parametrize(
    "question", [MOLDING_CHOICE, MOLDING_CHOICE_EXPLICIT, MOLDING_CHOICE_REWRITTEN]
)
def test_molding_choice_uses_existing_reviewed_card_before_wood_request(
    monkeypatch, has_project, question
):
    kb = repo_kb()
    monkeypatch.setattr(settings, "llm_live", True)
    facts = ProjectFacts(trades=["mokgong", "dobae"]) if has_project else None
    task = Task(
        text=question,
        route="trade",
        trades=["mokgong"],
        policy=[],
        ctx=_context(),
        facts=facts,
    )

    def unexpected(*args, **kwargs):
        raise AssertionError("승인된 답 카드 대신 다른 검색/상담을 호출하면 안 돼요")

    monkeypatch.setattr(agent, "_request_for_task", unexpected)
    part = agent.run(task, kb, unexpected)
    result = asyncio.run(agent.run_llm(task, kb, part))
    card = kb.cards.by_id["mokgong.choose.molding-dobae-only"]
    assert result is part
    assert part.used_cards == [card.tag]
    assert {"K913", "K178", "K136"} <= set(part.used_chunks)
    first = part.sections[0].sentences[0]
    assert "지장이 없다면" in first.text and "꼭 교체할 필요는 없어요" in first.text
    assert set(first.cites) == {"K913", "K178"}
    assert set(first.cites) <= {s["ref"] for s in part.sections[0].sources}
    assert any(
        "몰딩을 떼지 않고" in sentence.text and "K913" in sentence.cites
        for section in part.sections
        for sentence in section.sentences
    )
    assert not part.unknown and not part.ask


def test_molding_choice_missing_source_does_not_bypass_approval(monkeypatch):
    kb = repo_kb()
    task = Task(
        text=MOLDING_CHOICE_EXPLICIT,
        route="trade",
        trades=["mokgong"],
        policy=[],
        ctx=_context(),
    )
    monkeypatch.delitem(kb.ix.by_ref, "K913")
    fallback = Part(route="trade", trade="mokgong", unknown=["승인 근거 없음"])
    seen = []

    def common(received, _kb):
        seen.append(received)
        return fallback

    assert agent.run(task, kb, common) is fallback
    assert seen == [task]


@pytest.fixture
def molding_turn(monkeypatch):
    """실제 run_turn/dispatch/merge를 사용하고 공종 상담의 외부 실행 경계만 대역한다."""
    seen = []
    evidence = "claim:mokgong.prep.base-condition@1:answer:0"
    abstention = "도배에 관한 승인 근거를 확인하지 못했습니다."

    def run_trade(task, _kb):
        seen.append((task.trades[0], task.text))
        if task.trades == ["dobae"]:
            return Part(route="trade", trade="dobae", unknown=[abstention])
        assert task.trades == ["mokgong"]
        return Part(
            route="trade",
            trade="mokgong",
            sections=[
                Section(
                    title="[목공]",
                    source="llm",
                    route="trade",
                    trade="mokgong",
                    sentences=[
                        Sentence(
                            text="몰딩 유지 가능 여부를 확인해 주세요. [근거 1]", cites=[evidence]
                        ),
                        Sentence(
                            text="실측 때 접점 상태를 확인해 주세요. [근거 1]", cites=[evidence]
                        ),
                    ],
                    sources=[{"ref": evidence, "title": "목공 바탕 상태 확인"}],
                )
            ],
            used_chunks=[evidence],
        )

    async def wood_result(task, kb, free):
        return free

    async def rewrite(*args, **kwargs):
        return None, []

    specialists = {"mokgong": Specialist(run_llm=wood_result)}
    monkeypatch.setattr(settings, "agent_context", True)
    monkeypatch.setattr(turn, "registered", lambda: specialists)
    monkeypatch.setattr(dispatch, "registered", lambda: specialists)
    monkeypatch.setattr(llm_mode, "rewrite", rewrite)
    monkeypatch.setitem(orchestrator.AGENTS, "trade", run_trade)
    return seen, evidence, abstention


@pytest.mark.parametrize(
    ("question", "route", "trades", "has_project"),
    [
        (MOLDING_CHOICE, "guide", [], False),
        (MOLDING_CHOICE, "multi", ["mokgong", "dobae"], True),
        (MOLDING_CHOICE_EXPLICIT, "multi", ["mokgong", "dobae"], True),
        (MOLDING_CHOICE_EXPLICIT, "trade", ["dobae"], False),
        (MOLDING_CHOICE_REWRITTEN, "multi", ["mokgong", "dobae"], True),
    ],
)
def test_molding_wallpaper_choice_only_dispatches_wood(
    monkeypatch, molding_turn, question, route, trades, has_project
):
    seen, evidence, abstention = molding_turn
    asks = (
        tuple(context.Ask(text=question, route="trade", trades=[code]) for code in trades)
        if route == "multi"
        else ()
    )

    async def read(text, history, **kwargs):
        assert kwargs["has_project"] == has_project
        return context.Read(
            text, GateResult(route=route, trades=trades, source="context"), asks=asks, own=True
        )

    monkeypatch.setattr(context, "read", read)
    facts = ProjectFacts(trades=["mokgong", "dobae"]) if has_project else None
    answer = asyncio.run(run_turn(question, _context(), kb=repo_kb(), facts=facts)).answer
    assert seen == [("mokgong", question)]
    assert answer.trace.route == "trade"
    assert answer.trace.trades == ["mokgong"]
    assert evidence in answer.trace.chunks
    assert "몰딩 유지 가능 여부" in answer.plain()
    assert abstention not in answer.plain()
    assert not answer.failed


@pytest.mark.parametrize("question", [MOLDING_CHOICE, MOLDING_CHOICE_REWRITTEN])
def test_molding_wallpaper_choice_with_no_context_read(monkeypatch, molding_turn, question):
    seen, _, _ = molding_turn

    async def read(*args, **kwargs):
        return None

    monkeypatch.setattr(context, "read", read)
    monkeypatch.setattr(
        gate, "gate", lambda *args, **kwargs: GateResult(route="guide", source="rule")
    )
    answer = asyncio.run(run_turn(question, _context(), kb=repo_kb())).answer
    assert seen == [("mokgong", question)]
    assert answer.trace.route == "trade" and not answer.failed


@pytest.mark.parametrize("gap", [" ", " " * 700])
@pytest.mark.parametrize("rewritten", [MOLDING_CHOICE, MOLDING_CHOICE_REWRITTEN])
def test_molding_wallpaper_choice_followup(monkeypatch, molding_turn, gap, rewritten):
    seen, _, _ = molding_turn
    history = [Turn(role="user", text="몰딩 상태가 좋고 도배만 다시 하려고 해요.")]

    async def read(text, past, **kwargs):
        assert past == history
        return context.Read(
            rewritten,
            GateResult(route="multi", trades=["mokgong", "dobae"], source="context"),
            asks=(context.Ask(text=rewritten, route="trade", trades=["mokgong", "dobae"]),),
        )

    monkeypatch.setattr(context, "read", read)
    answer = asyncio.run(
        run_turn(f"그럼{gap}꼭 교체해야 하나요?", _context(), kb=repo_kb(), history=history)
    ).answer
    assert seen == [("mokgong", rewritten)]
    assert answer.trace.route == "trade" and not answer.failed


@pytest.mark.parametrize("has_project", [False, True])
@pytest.mark.parametrize("duplicate_asks", [False, True])
def test_resolved_molding_followup_returns_grounded_direct_answer(
    monkeypatch, has_project, duplicate_asks
):
    history = [Turn(role="user", text="몰딩 상태가 좋고 도배만 다시 하려고 해요.")]
    facts = ProjectFacts(trades=["mokgong", "dobae"]) if has_project else None

    async def read(text, past, **kwargs):
        assert past == history
        assert kwargs["has_project"] == has_project
        codes = ["mokgong", "dobae"]
        asks = (
            tuple(
                context.Ask(text=MOLDING_CHOICE_REWRITTEN, route="trade", trades=[code])
                for code in codes
            )
            if duplicate_asks
            else (
                context.Ask(
                    text="도배만 할 경우 몰딩 교체가 필요한지", route="trade", trades=codes
                ),
            )
        )
        return context.Read(
            MOLDING_CHOICE_REWRITTEN,
            GateResult(route="multi", trades=codes, source="context"),
            asks=asks,
        )

    def unexpected(*args, **kwargs):
        raise AssertionError("검토 카드를 사용하면 하위 상담은 필요 없어요")

    monkeypatch.setattr(settings, "agent_context", True)
    monkeypatch.setattr(settings, "llm_live", True)
    monkeypatch.setattr(context, "read", read)
    monkeypatch.setattr(agent, "_request_for_task", unexpected)
    answer = asyncio.run(
        run_turn(
            "그럼 꼭 교체해야 하나요?",
            _context(),
            kb=repo_kb(),
            facts=facts,
            history=history,
        )
    ).answer
    assert answer.trace.route == "trade"
    assert answer.trace.trades == ["mokgong"]
    assert not answer.failed and not answer.unknown
    assert answer.trace.failed_parts == 0
    first = answer.sections[0].sentences[0]
    assert "꼭 교체할 필요는 없어요" in first.text
    assert {"K913", "K178"} <= set(first.cites)
    assert "승인된 근거를 확인하지 못해" not in answer.plain()


def test_molding_and_independent_wallpaper_question_keep_both_parts(monkeypatch, molding_turn):
    seen, evidence, abstention = molding_turn
    dobae = "도배 시공 방법도 알려주세요."
    question = f"{MOLDING_CHOICE} {dobae}"

    async def read(text, history, **kwargs):
        return context.Read(
            text,
            GateResult(route="multi", trades=["mokgong", "dobae"], source="context"),
            asks=(
                context.Ask(text=MOLDING_CHOICE, route="trade", trades=["mokgong"]),
                context.Ask(text=dobae, route="trade", trades=["dobae"]),
            ),
        )

    monkeypatch.setattr(context, "read", read)
    answer = asyncio.run(run_turn(question, _context(), kb=repo_kb())).answer
    assert sorted(seen) == sorted([("mokgong", MOLDING_CHOICE), ("dobae", dobae)])
    assert answer.trace.route == "multi"
    assert answer.trace.failed_parts == 1
    assert evidence in answer.trace.chunks
    assert abstention in answer.plain()


def test_free_molding_and_independent_wallpaper_question_keep_both_parts(molding_turn):
    seen, _, _ = molding_turn
    question = "도배만 다시 하는 방법을 알려 주고 몰딩도 꼭 교체해야 하나요?"
    ctx = _context().model_copy(update={"mode": "free"})
    facts = ProjectFacts(trades=["dobae", "mokgong"])
    answer = asyncio.run(run_turn(question, ctx, kb=repo_kb(), facts=facts)).answer
    assert answer.trace.route == "multi"
    assert {trade for trade, _ in seen} == {"dobae", "mokgong"}


@pytest.mark.parametrize("has_project", [False, True])
@pytest.mark.parametrize("independent", [False, True])
def test_molding_preserves_context_request_units_before_own_words(
    monkeypatch, molding_turn, has_project, independent
):
    seen, _, abstention = molding_turn
    question = (
        "도배만 다시 하는 방법을 알려 주고 몰딩도 꼭 교체해야 하나요?"
        if independent
        else MOLDING_CHOICE_REWRITTEN
    )
    wood = "몰딩도 꼭 교체해야 하나요?" if independent else question
    wallpaper = "도배만 다시 하는 방법을 알려 주세요." if independent else question
    model_asks = [
        context.Ask(text=wallpaper, route="trade", trades=["dobae"]),
        context.Ask(text=wood, route="trade", trades=["mokgong"]),
    ]
    assert len(gate.parts_of(question)) == 1

    async def structured(role, schema, messages):
        assert schema is context.Reading
        return schema(
            kind="new",
            social="none",
            danger=[],
            standalone=question,
            asks=model_asks,
            brief=[],
        )

    monkeypatch.setattr(context.llm, "structured", structured)
    read = asyncio.run(context.read(question, [], has_project=has_project))
    assert read is not None and read.gate.route == "multi"
    # 두 물음이 같은 원문 마디를 찾아도 원래 요청 단위가 사라지지 않는다.
    assert [a.text for a in read.asks] == [question, question]
    assert read.request_asks == tuple(model_asks)
    assert turn._one_molding_request(read.request_asks) is not independent

    run_trade = orchestrator.AGENTS["trade"]

    def answered_trade(task, kb):
        if task.trades != ["dobae"]:
            return run_trade(task, kb)
        seen.append(("dobae", task.text))
        return Part(
            route="trade",
            trade="dobae",
            sections=[
                Section(
                    route="trade",
                    trade="dobae",
                    source="template",
                    sentences=[Sentence(text="도배 전에는 벽 바탕을 확인해 주세요.")],
                )
            ],
        )

    monkeypatch.setitem(orchestrator.AGENTS, "trade", answered_trade)
    facts = ProjectFacts(trades=["mokgong", "dobae"]) if has_project else None
    answer = asyncio.run(run_turn(question, _context(), kb=repo_kb(), facts=facts)).answer
    expected = ["dobae", "mokgong"] if independent else ["mokgong"]
    assert sorted(code for code, _ in seen) == sorted(expected)
    assert answer.trace.route == ("multi" if independent else "trade")
    assert set(answer.trace.trades) == set(expected)
    assert ("도배 전에는 벽 바탕을 확인해 주세요." in answer.plain()) is independent
    assert "몰딩 유지 가능 여부" in answer.plain()
    assert abstention not in answer.plain()
    assert not answer.failed and answer.trace.failed_parts == 0


def test_free_molding_direct_question_keeps_single_wood_route(monkeypatch, molding_turn):
    seen, _, _ = molding_turn
    monkeypatch.setattr(
        gate,
        "gate",
        lambda *args, **kwargs: GateResult(
            route="multi", trades=["dobae", "mokgong"], source="rule"
        ),
    )
    ctx = _context().model_copy(update={"mode": "free"})
    answer = asyncio.run(run_turn(MOLDING_CHOICE_EXPLICIT, ctx, kb=repo_kb())).answer
    assert seen == [("mokgong", MOLDING_CHOICE_EXPLICIT)]
    assert answer.trace.route == "trade" and not answer.failed


@pytest.mark.parametrize(
    ("separator", "assignment"),
    [(None, "separate")]
    + [
        (s, assignment)
        for s in ("알려 주고 ", "알려 주세요. ", "알려 주세요. 그리고 ")
        for assignment in ("separate", "combined", "contextual", "contextual_rephrased")
    ],
)
def test_wallpaper_method_uses_reviewed_cards(monkeypatch, separator, assignment):
    import json

    from app.agent.v3.specialists.dobae.generation import AnswerOutput
    from app.agent.v3.specialists.dobae.question import QuestionOutput

    method = "도배만 다시 하는 방법"
    wood = "몰딩도 꼭 교체해야 하나요?"
    question = f"{method}을 {separator}{wood}" if separator else f"{method} 알려 주세요"
    asks = [context.Ask(text=f"{method}을 알려 주세요.", route="trade", trades=["dobae"])]
    if separator:
        codes = ["dobae", "mokgong"] if assignment.startswith("contextual") else ["mokgong"]
        wood_ask = f"도배만 다시 할 때 {wood}" if assignment == "contextual_rephrased" else wood
        asks.append(context.Ask(text=wood_ask, route="trade", trades=codes))
    if assignment == "combined":
        asks = [context.Ask(text=question, route="trade", trades=["dobae", "mokgong"])]
    interpreted = []

    async def structured(role, schema, messages):
        if schema is context.Reading:
            return schema(
                kind="new", social="none", danger=[], standalone=question, asks=asks, brief=[]
            )
        if schema is QuestionOutput:
            said = json.loads(messages[1][1])["질문"]
            assert said in question and "몰딩" not in said and method in said
            interpreted.append(said)
            return schema(
                facts=[],
                request={
                    "question": method,
                    "quote": said,
                    "card_indices": [],
                    "purpose": "explain",
                    "answer_items": [method],
                },
                trade_mentions=[{"trade": "dobae", "role": "requested", "quote": "도배"}],
                intent={
                    "scope": "construction",
                    "quote": said,
                    "price_requested": False,
                    "requested_routes": ["trade"],
                },
            )
        assert schema is AnswerOutput  # 검토 완료된 목공 카드를 다시 쓰지 않는다.
        # 생성 문장이 없어도 검토된 방법 카드가 원문 요구를 답한다.
        return schema(answer_points=[])

    async def unexpected(*args, **kwargs):
        pytest.fail("검토 완료된 카드가 있는데 목공 하위 상담을 호출했어요")

    monkeypatch.setattr(context.llm, "structured", structured)
    monkeypatch.setattr(settings, "agent_context", True)
    monkeypatch.setattr(settings, "llm_live", True)
    monkeypatch.setattr(agent, "_run_assigned", unexpected)
    kb = repo_kb()
    seen = []
    real_run = orchestrator.AGENTS["trade"]

    def observe(task, knowledge):
        seen.append(task)
        return real_run(task, knowledge)

    monkeypatch.setitem(orchestrator.AGENTS, "trade", observe)
    answer = asyncio.run(run_turn(question, _context(), kb=kb)).answer
    assert sorted(task.trades[0] for task in seen) == (
        ["dobae", "mokgong"] if separator else ["dobae"]
    )
    assert len(interpreted) == 1
    tasks = {task.trades[0]: task for task in seen}
    assert tasks["dobae"].text.startswith(method) and "몰딩" not in tasks["dobae"].text
    assert "초배" in answer.plain() and "정배" in answer.plain()
    assert "확인하지 못" not in answer.plain() and "확실하게는 모르겠어요" not in answer.plain()
    assert not answer.failed and not answer.unknown
    if not separator:
        assert answer.trace.route == "trade" and answer.trace.trades == ["dobae"]
        assert answer.trace.cards == ["card:dobae.method.steps@1"]
        assert {"K188", "K149", "K743", "K189"} <= set(answer.trace.chunks)
        return
    assert tasks["mokgong"].text == f"도배만 다시 할 때 {wood}"
    for task in tasks.values():
        assert task.source_question == question
        assert all(question[start:end] == quote for start, end, quote in task.source_spans)
    assigned = agent._request_for_task(tasks["mokgong"])
    assert assigned.assigned_question == f"도배만 다시\n{wood}"
    assert answer.trace.route == "multi" and answer.trace.failed_parts == 0
    assert sorted(answer.trace.parts) == ["trade:dobae", "trade:mokgong"]
    assert set(answer.trace.cards) == {
        "card:dobae.method.steps@1",
        "card:mokgong.choose.molding-dobae-only@1",
    }
    assert {"K188", "K149", "K743", "K189", "K913", "K178", "K136"} <= set(answer.trace.chunks)
    assert "꼭 교체할 필요는 없어요" in answer.plain()


def test_single_molding_question_with_real_context_stays_wood_only(monkeypatch):
    question = MOLDING_CHOICE_EXPLICIT

    async def structured(role, schema, messages):
        assert schema is context.Reading
        return schema(
            kind="new",
            social="none",
            danger=[],
            standalone=question,
            asks=[
                context.Ask(text=question, route="trade", trades=[code])
                for code in ("dobae", "mokgong")
            ],
            brief=[],
        )

    monkeypatch.setattr(context.llm, "structured", structured)
    monkeypatch.setattr(settings, "agent_context", True)
    monkeypatch.setattr(settings, "llm_live", True)
    answer = asyncio.run(run_turn(question, _context(), kb=repo_kb())).answer
    assert answer.trace.route == "trade" and answer.trace.trades == ["mokgong"]
    assert answer.trace.cards == ["card:mokgong.choose.molding-dobae-only@1"]
    assert {"K913", "K178", "K136"} <= set(answer.trace.chunks)
    assert "꼭 교체할 필요는 없어요" in answer.plain()
    assert not answer.failed and not answer.unknown


def test_combined_trade_order_is_not_split_into_independent_requests():
    question = "몰딩을 바꿔 주고 도배할 때 작업 순서는 어떻게 돼요?"
    asks = (context.Ask(text=question, route="trade", trades=["mokgong", "dobae"]),)
    task = Task(
        text=question, route="multi", trades=["mokgong", "dobae"], policy=[], ctx=_context()
    )
    assert [t.text for t in turn._ask_tasks(asks, task, own=True, request_asks=asks)] == [
        question,
        question,
    ]


def test_independent_request_explicitly_asking_both_trades_keeps_both(monkeypatch):
    method = "도배만 다시 하는 방법을 알려 주고"
    order = "도배와 몰딩 작업 순서도 알려 주세요"
    question = f"{method} {order}."
    asks = [
        context.Ask(text="도배만 다시 하는 방법을 알려 주세요.", route="trade", trades=["dobae"]),
        context.Ask(text=order, route="trade", trades=["dobae", "mokgong"]),
    ]

    async def structured(role, schema, messages):
        assert schema is context.Reading
        return schema(
            kind="new", social="none", danger=[], standalone=question, asks=asks, brief=[]
        )

    monkeypatch.setattr(context.llm, "structured", structured)
    read = asyncio.run(context.read(question, []))
    assert read is not None and read.gate.route == "multi"
    task = Task(text=question, route="multi", trades=read.gate.trades, policy=[], ctx=_context())
    tasks = turn._ask_tasks(read.asks, task, own=read.own, request_asks=read.request_asks)
    assert [(t.trades, t.text) for t in tasks] == [
        (["dobae"], method),
        (["dobae"], order),
        (["mokgong"], order),
    ]
    for t in tasks:
        assert t.source_question == question
        assert all(question[start:end] == quote for start, end, quote in t.source_spans)

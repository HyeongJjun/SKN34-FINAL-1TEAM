"""PR #317의 답변 누락과 비가격 질문을 외부 호출 없이 재현한다."""

import asyncio
import json
import uuid
from dataclasses import replace
from datetime import date

import pytest
from v3_kb import repo_kb

from app.agent import llm
from app.agent.v3 import context, dispatch, trade_agent, turn
from app.agent.v3.answer import Part, Task
from app.agent.v3.schemas import (
    GateResult,
    ProjectFacts,
    Section,
    Sentence,
    StandardFacts,
    TurnContext,
)
from app.agent.v3.specialists.dobae import retrieval
from app.agent.v3.specialists.dobae.agent import _grounded_part
from app.agent.v3.specialists.dobae.question import (
    AnswerPoint,
    Conditions,
    EvidenceSelection,
)
from app.agent.v3.specialists.dobae.test_followup import knowledge, shown
from app.config import settings
from app.knowledge import bm25, cards

CTX = TurnContext(user_id=uuid.UUID(int=0), today=date(2026, 12, 6), mode="llm")
FACTS = ProjectFacts(
    stage="standard",
    trades=["dobae"],
    standard=StandardFacts(total=1_100_000, supply=1_000_000, vat=100_000),
)


@pytest.mark.parametrize(
    "requested,duplicate", [(False, False), (True, False), (None, False), (False, True)]
)
def test_review_price_intent_controls_final_answer(monkeypatch, requested, duplicate):
    text = "기존 벽지 철거가 왜 필요한지 알려 주세요. 금액은 묻는 게 아니에요."
    passage = "기존 벽지를 철거하면 새 벽지를 붙일 바탕의 상태를 확인할 수 있다."
    calls = []
    monkeypatch.setattr(settings, "agent_context", True)

    async def read(text, history, **kwargs):
        return context.Read(
            text=text,
            gate=GateResult(
                route="multi" if duplicate else "trade",
                trades=["dobae", "demolition"] if duplicate else ["dobae"],
                policy=["price"],
                source="context",
            ),
            asks=(context.Ask(text=text, route="trade", trades=["dobae", "demolition"]),)
            if duplicate
            else (),
        )

    async def structured(role, schema, messages, **kwargs):
        calls.append(schema.__name__)
        if schema.__name__ == "QuestionOutput":
            return schema.model_validate(
                {
                    "facts": [],
                    "request": {
                        "question": text,
                        "quote": text,
                        "card_indices": [],
                        "purpose": "explain",
                        "answer_items": ["철거가 왜 필요한지"],
                    },
                    "intent": {
                        "scope": "construction",
                        "quote": text,
                        "price_requested": requested,
                    },
                    "trade_mentions": [{"trade": "dobae", "role": "requested", "quote": text}],
                }
            )
        return schema.model_validate(
            {
                "answer_points": [
                    {
                        "item": "철거가 왜 필요한지",
                        "explanation": "철거하면 새 벽지를 붙일 바탕 상태를 확인할 수 있어요.",
                        "evidence": [{"ref": "K1", "quote": passage}],
                        "support": "direct",
                        "applicability": "general",
                    }
                ]
            }
        )

    monkeypatch.setattr(context, "read", read)
    monkeypatch.setattr(llm, "structured", structured)
    answer = asyncio.run(turn.run_turn(text, CTX, kb=knowledge(passage), facts=FACTS)).answer
    if requested is False:
        assert calls == ["QuestionOutput", "AnswerOutput"]
        assert "바탕 상태를 확인" in answer.plain()
        assert not answer.calc and not answer.cards
        assert "1,100,000" not in answer.plain()
        assert answer.trace.trades == ["dobae"]
        assert "price" not in answer.trace.policy
    else:
        assert any(box.ref == "standard.total" for box in answer.calc)
        assert calls == ["QuestionOutput"]


def test_review_generation_candidates_include_relevant_card_evidence():
    text = "기존 벽지 철거가 왜 필요한지 알려 주세요. 금액은 묻는 게 아니에요."
    candidates = json.loads(retrieval.question_context(repo_kb(), text, ""))["evidence_candidates"]
    assert len(candidates) <= 6
    assert any(c["ref"] == "K740" and "들뜨거나 떨어질" in c["text"] for c in candidates)
    assert all(c["source_type"] not in {"book", "pumsem"} for c in candidates)


@pytest.mark.parametrize("code", ["dobae", "mokgong"])
def test_review_denied_price_does_not_override_other_trade(code):
    text = "도배 합계 알려줘라는 뜻이 아니라 기존 벽지 처리만 설명해 주세요."
    c = Conditions(price_requested=False, generation_skipped=True)
    kb = replace(knowledge(), interpretations={("dobae", text): c}, cards=cards.build([]))
    task = Task(text=text, route="trade", trades=[code], policy=["price"], ctx=CTX, facts=FACTS)
    part = trade_agent.run(task, kb)
    assert bool(part.calc) is (code == "mokgong")


def test_review_nonprice_skipped_generation_does_not_use_price_card():
    text = "도배 견적서에 초배가 따로 있는데 꼭 해야 해요?"
    c = Conditions(price_requested=False, generation_skipped=True)
    kb = replace(repo_kb(), interpretations={("dobae", text): c})
    task = Task(text=text, route="trade", trades=["dobae"], policy=["price"], ctx=CTX, facts=FACTS)
    part = trade_agent.run(task, kb)
    assert not part.calc
    assert "card:dobae.price.quote-items@1" not in part.used_cards


def test_review_multi_keeps_other_answer_and_uses_verified_card(monkeypatch):
    text = "문틀 교체는 목공에서 어떻게 하고, 도배할 때 기존 벽지는 어떻게 처리해요?"
    item = "기존 벽지는 어떻게 처리해요"
    kb = repo_kb()
    c = Conditions(
        evidence_reviewed=True,
        answer_items=(item,),
        answer_points=(
            AnswerPoint(
                item=item,
                evidence=[
                    EvidenceSelection(
                        ref="K188", quote="도배는 표면 정리 → 초배 → 정배 → 마무리 순서다."
                    )
                ],
                support="conditional",
                conditions=["원문에 없는 적용 조건"],
                applicability="unconfirmed",
            ),
        ),
    )
    kb = replace(kb, interpretations={("dobae", text): c})
    original = dispatch.orchestrator.AGENTS["trade"]

    def run(task, kb):
        if task.trades == ["mokgong"]:
            return Part(
                sections=[
                    Section(route="trade", trade="mokgong", sentences=[Sentence(text="목공 응답")])
                ],
                route="trade",
                trade="mokgong",
            )
        return original(task, kb)

    monkeypatch.setitem(dispatch.orchestrator.AGENTS, "trade", run)
    monkeypatch.setattr(dispatch, "_loop_of", lambda task: None)
    tasks = [
        Task(text=text, route="trade", trades=[code], policy=[], ctx=CTX)
        for code in ("mokgong", "dobae")
    ]
    # 도배의 보완은 다른 담당을 다시 호출하지 않는다.
    parent = Task(text=text, route="multi", trades=["mokgong", "dobae"], policy=[], ctx=CTX)
    done = asyncio.run(dispatch.run(parent, kb, tasks))
    part = done.part
    assert done.failed == 0 and "목공 응답" in shown(part)
    assert any(tag.startswith("card:dobae.method.overlay-or-strip@") for tag in part.used_cards)
    assert "뜯어" in shown(part)
    assert "원문에 없는 적용 조건" not in shown(part)
    assert not part.calc and not part.ask


@pytest.mark.parametrize("kind", ["kcs", "book", "experience"])
def test_review_fallback_extract_uses_independently_selected_quote(kind):
    passage = "코팅된 벽지는 부드러운 천으로 닦는다."
    kb = knowledge(passage)
    if kind != "kcs":
        kb = replace(
            kb,
            ix=bm25.build(
                [bm25.Chunk("K1", "spec", passage, trades=("도배",), rid="care")],
                {"spec": bm25.Doc(title="자료", kind=kind)},
            ),
        )
    c = Conditions(
        answer_items=("코팅된 벽지는 어떻게 닦나요", "도배 후 환기는 어떻게 하나요"),
        evidence_quotes=(EvidenceSelection(ref="K1", quote=passage),),
    )
    part = _grounded_part(kb, c)
    assert (passage in shown(part)) is (kind == "kcs")
    assert "도배 후 환기는 어떻게 하나요’에 답할 근거" in shown(part)
    if kind == "kcs":
        assert "현장 미확인" in shown(part)
        assert part.used_chunks == ["K1"]


def test_review_failed_generation_keeps_failure_notice():
    passage = "코팅된 벽지는 부드러운 천으로 닦는다."
    c = Conditions(
        answer_items=("코팅된 벽지는 어떻게 닦나요",),
        evidence_quotes=(EvidenceSelection(ref="K1", quote=passage),),
        generation_failed=True,
    )
    part = _grounded_part(knowledge(passage), c)
    assert "설명을 만들지 못했어요" in shown(part)
    assert not part.used_chunks


def test_review_fallback_preserves_accepted_item_and_rejects_invalid_ref():
    passage = "코팅된 벽지는 부드러운 천으로 닦는다."
    valid = EvidenceSelection(ref="K1", quote=passage)
    c = Conditions(
        answer_items=("코팅된 벽지는 어떻게 닦나요", "도배 후 환기는 어떻게 하나요"),
        answer_points=(
            AnswerPoint(
                item="코팅된 벽지는 어떻게 닦나요",
                evidence=[valid],
                explanation="코팅된 벽지는 부드러운 천으로 닦는 기준이에요.",
                support="conditional",
                conditions=["코팅된 벽지"],
                applicability="unconfirmed",
            ),
        ),
        evidence_quotes=(EvidenceSelection(ref="K99999", quote="도배 후 환기는 잠시 미룬다."),),
    )
    part = _grounded_part(knowledge(passage), c)
    assert shown(part).count(c.answer_points[0].explanation) == 1
    assert "도배 후 환기는 어떻게 하나요’에 답할 근거" in shown(part)
    assert part.used_chunks == ["K1"]

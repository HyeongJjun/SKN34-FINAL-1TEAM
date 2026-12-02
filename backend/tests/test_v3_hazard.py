"""지금 위험한 일을 겪는 말이면 담당 · 모드와 상관없이 몸을 지키는 글이 맨 앞에 온다. LLM 호출 없음."""

import asyncio
import uuid
from datetime import date

import pytest
from v3_kb import repo_kb

from app.agent import llm
from app.agent.v3 import agent_loop, context, hazard, templates, turn
from app.agent.v3.schemas import GateResult, TurnContext
from app.config import settings

KB = repo_kb()
GAS, ELEC, FUEL, FALL, CO, ASB = (h.text for h in hazard.HAZARDS)


@pytest.mark.parametrize(
    ("said", "want"),
    [
        ("주방에서 가스 냄새가 나요", GAS),
        ("싱크대 뜯다가 가스 호스를 건드렸어요", GAS),
        ("가스가 새는 것 같은데 어떡해요", GAS),
        ("콘센트에서 지직거리는 소리가 나요", ELEC),
        ("물이 새서 벽 콘센트까지 젖었어요 닦아도 되나요", ELEC),
        ("두꺼비집에서 타는 냄새가 나요", ELEC),
        ("천장에서 물이 새서 조명에 물이 떨어져요", ELEC),
        ("바닥에 시너를 쏟았어요", FUEL),
        ("천장이 내려앉을 것 같아요", FALL),
        ("보일러 켜니까 머리가 아프고 어지러워요", CO),
        ("석면 텍스 뜯어도 되나요", ASB),
        ("90년에 지은 집인데 옛날 아스타일을 그라인더로 갈아도 돼요?", ASB),
    ],
)
def test_danger_words_get_a_fixed_text(said, want):
    assert hazard.notices(said, "") == [want]


@pytest.mark.parametrize(
    "said",
    [
        "가스레인지 새로 사면 배관도 바꿔요?",
        "가스 배관을 옮기려면 어디에 맡겨요?",
        "콘센트 위치를 옮기고 싶어요",
        "조명을 매립등으로 바꾸면 얼마예요?",
        "새 장판에서 냄새가 나요",
        "바닥 수평이 안 맞아서 바닥을 갈아야 하나요",
        "옛날 장판을 걷어 내고 새로 깔아도 돼요?",
        "보일러는 며칠 꺼야 해요?",
        "벽지가 들떠서 떨어질 것 같아요",
        "강마루 스크래치는 어떻게 고쳐요?",
        "타일을 깨고 새로 붙여야 하나요",
    ],
)
def test_ordinary_questions_get_nothing(said):
    assert hazard.notices(said, "") == []


def test_text_is_not_added_when_the_answer_already_says_it():
    told = (
        "밸브를 잠그고 창문을 열어 환기하세요. 전기 스위치는 만지지 말고 밖에서 119에 연락하세요."
    )
    assert hazard.notices("가스 냄새가 나요", told) == []
    assert hazard.notices("가스 냄새가 나요", "설비 업체에 물어보세요.") == [GAS]


def _run(text, mode="free"):
    ctx = TurnContext(user_id=uuid.uuid4(), today=date(2026, 12, 2), mode=mode)
    return asyncio.run(turn.run_turn(text, ctx, kb=KB)).answer


def _first(ans):
    return ans.lead or ans.sections[0].sentences[0].text


@pytest.mark.parametrize("trades", [["plumbing"], ["floor"], ["electric", "floor"], []])
def test_any_desk_starts_with_the_safety_text(monkeypatch, trades):
    async def down(*a, **k):
        raise llm.LLMError("시험: 호출 없음")

    async def read(text, history, **k):
        g = GateResult(route="trade" if trades else "guide", trades=trades, source="model")
        return context.Read(text, g)

    for name in ("structured", "chat_tools", "jev_choice", "embed_query"):
        monkeypatch.setattr(llm, name, down)
    monkeypatch.setattr(settings, "agent_context", True)
    monkeypatch.setattr(context, "read", read)
    assert _first(_run("장판 걷다가 가스 호스를 건드렸어요 냄새가 나요", "llm")) == GAS


def test_free_mode_starts_with_the_safety_text():
    ans = _run("콘센트에서 지직거리고 탄 냄새가 나요")
    assert _first(ans) == ELEC and templates.UNKNOWN not in ans.unknown


def test_social_words_still_get_the_safety_text(monkeypatch):
    async def read(text, history, **k):
        return context.Read(text, GateResult(route="guide", source="model"), "upset")

    monkeypatch.setattr(settings, "agent_context", True)
    monkeypatch.setattr(context, "read", read)
    assert _first(_run("콘센트에서 불꽃이 튀어서 무서워요", "llm")) == ELEC


def test_warning_sentence_survives_the_scope_check():
    assert agent_loop.WARN.search("그라인더로 직접 갈거나 깨지 말고 석면 조사부터 받으세요.")
    assert not agent_loop.WARN.search("석면은 걱정하지 마세요.")
    assert not agent_loop.WARN.search("석면 텍스는 직접 뜯어도 돼요.")

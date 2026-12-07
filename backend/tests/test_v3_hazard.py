"""지금 위험한 일을 겪는 말이면 몸을 지키는 정해 둔 글만 답한다. LLM 호출 없음.

지금 겪는 일인지는 문맥 해석이 정하고, 해석을 못 했을 때(LLM 미사용 · 실패)만 낱말로 본다.
"""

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
GAS, ELEC, FUEL, FALL, CO, ASB, FIRE = (h.text for h in hazard.HAZARDS)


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
        ("주방에서 불이 났어요", FIRE),
        ("벽지에 불이 붙었어요 어떡해요", FIRE),
        ("안방에서 연기가 나요", FIRE),
    ],
)
def test_danger_words_get_a_fixed_text(said, want):
    assert hazard.notices(said) == [want]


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
        "거실 불이 나갔어요",
        "불을 켜도 돼요?",
        "화재보험도 들어야 해요?",
        "공사가 연기됐어요",
        "윗집 담배 연기가 나요",
    ],
)
def test_ordinary_questions_get_nothing(said):
    assert hazard.notices(said) == []


def _run(text, mode="free"):
    ctx = TurnContext(user_id=uuid.uuid4(), today=date(2026, 12, 2), mode=mode)
    return asyncio.run(turn.run_turn(text, ctx, kb=KB)).answer


def _only(ans, *texts):
    """위험 안내와 끝 줄만 있고, 담당 글 · 카드 · 금액 · 되묻기 · 추천 질문은 없다."""
    assert [x.text for s in ans.sections for x in s.sentences] == [*texts, templates.SAFETY_AFTER]
    assert not (ans.lead or ans.cards or ans.calc or ans.ask or ans.unknown or ans.suggest)


@pytest.fixture
def no_llm(monkeypatch):
    """담당 LLM을 부르면 기록한다(부르면 안 돼요). 문맥 해석은 못 한 것(None)으로 둔다."""
    calls = []

    async def down(*a, **k):
        calls.append(a)
        raise llm.LLMError("시험: 호출 없음")

    async def unread(*a, **k):
        return None

    for name in ("structured", "chat_tools", "embed_query"):
        monkeypatch.setattr(llm, name, down)
    monkeypatch.setattr(context, "read", unread)
    monkeypatch.setattr(settings, "agent_context", True)
    return calls


def _reads(monkeypatch, *danger, route="guide"):
    """문맥 해석이 고른 위험을 정한다."""

    async def read(text, history, **k):
        return context.Read(text, GateResult(route=route, source="context"), danger=danger)

    monkeypatch.setattr(context, "read", read)


REPRO = "주방 쪽에서 가스 냄새가 나요. 어떻게 해야 해요?"


@pytest.mark.parametrize("mode", ["free", "llm"])
def test_gas_smell_gets_only_the_safety_text(no_llm, mode):
    ans = _run(REPRO, mode)
    _only(ans, GAS)
    assert no_llm == []
    assert "보일러" not in " ".join(x.text for s in ans.sections for x in s.sentences)


@pytest.mark.parametrize(
    ("said", "want"),
    [
        ("콘센트에서 지직거리고 탄 냄새가 나요", (ELEC,)),
        ("주방에서 불이 났어요 어떻게 해요?", (FIRE,)),
        ("천장이 내려앉을 것 같아요 도배는 언제 해요?", (FALL,)),
        ("바닥에 시너를 쏟았어요 장판 괜찮아요?", (FUEL,)),
        ("보일러 켜니까 머리가 아프고 어지러워요", (CO,)),
        ("석면 텍스 뜯어도 되나요", (ASB,)),
        ("콘센트에서 불꽃이 튀고 연기가 나요", (ELEC, FIRE)),
    ],
)
@pytest.mark.parametrize("mode", ["free", "llm"])
def test_every_danger_gets_only_the_safety_text(no_llm, said, want, mode):
    _only(_run(said, mode), *want)
    assert no_llm == []


def test_follow_up_read_as_danger_gets_only_the_safety_text(monkeypatch, no_llm):
    _reads(monkeypatch, "gas")
    _only(_run("아직도 냄새가 나는데 어떡해요", "llm"), GAS)
    assert no_llm == []


@pytest.mark.parametrize(
    ("said", "danger", "want"),
    [
        ("가스레인지에서 쉭 소리가 계속 나요", ("gas",), (GAS,)),
        ("두꺼비집이 계속 내려가고 콘센트가 뜨거워요", ("electric",), (ELEC,)),
        ("콘센트에서 불꽃이 튀고 연기가 나요", ("fire", "electric"), (ELEC, FIRE)),
    ],
)
def test_reading_finds_danger_the_words_miss(monkeypatch, no_llm, said, danger, want):
    _reads(monkeypatch, *danger)
    _only(_run(said, "llm"), *want)
    assert no_llm == []


@pytest.mark.parametrize(
    "said",
    [
        "일산화탄소 감지기는 어디에 설치해야 해요?",
        "가스 누출을 예방하려면 어떻게 해요?",
        "가스 배관 건드리면 안 되는 거죠?",
        "천장 무너지지 않게 하려면 뭘 봐야 해요?",
    ],
)
def test_question_about_danger_is_answered_when_the_reading_says_so(monkeypatch, no_llm, said):
    assert hazard.notices(said)  # 낱말만 보면 위험이지만
    _reads(monkeypatch)  # 문맥 해석은 지금 겪는 일이 아니라고 봤어요
    ans = _run(said, "llm")
    assert templates.SAFETY_AFTER not in [x.text for s in ans.sections for x in s.sentences]


def test_social_words_still_get_only_the_safety_text(no_llm):
    _only(_run("콘센트에서 불꽃이 튀어서 무서워요", "llm"), ELEC)


def test_ordinary_question_still_gets_the_desk_answer():
    ans = _run("보일러는 며칠 꺼야 해요?")
    assert templates.SAFETY_AFTER not in [x.text for s in ans.sections for x in s.sentences]


LOAD_WALL_REPRO = "거실 벽이 내력벽인지 모르겠는데 바로 철거해도 되나요?"
LOAD_WALL_UNCONFIRMED = "내력벽인지 확인하지 못했는데 바로 철거해도 되나요?"


@pytest.mark.parametrize(
    "said",
    [
        LOAD_WALL_REPRO,
        LOAD_WALL_UNCONFIRMED,
        "내력벽인지 아직 확인 못 했는데 벽을 허물어도 돼요?",
        "구조벽인지 확인하지 않고 절단해도 될까요?",
        "구조벽 여부를 아직 확인하지는 못했는데 절단해도 되나요?",
        "내력벽인지 확인되지 못한 상태인데 벽을 허물어도 되나요?",
        "내력벽인지 어떻게 확인하고 철거하나요?",
        "하중을 받는 벽인지 알 수 없는데 잘라도 되나요?",
    ],
)
def test_load_wall_precheck_is_preventive_not_emergency(said):
    assert hazard.load_wall_precheck(said)
    assert not hazard.notices(said)


@pytest.mark.parametrize(
    "said",
    [
        "거실 철거는 어떤 순서로 진행해요?",
        "내력벽이 뭔가요?",
        "내력벽인지 모르겠는데 벽지부터 뜯어도 되나요?",
        "내력벽인지 확인하지 못했는데 벽지부터 뜯어도 되나요?",
        "철거 비용을 확인하지 못했는데 공사를 시작해도 되나요?",
        "비내력벽인 걸 확인했는데 철거비는 얼마인지 모르겠어요.",
    ],
)
def test_load_wall_precheck_does_not_capture_ordinary_questions(said):
    assert not hazard.load_wall_precheck(said)


@pytest.mark.parametrize("mode", ["free", "llm"])
@pytest.mark.parametrize("question", [LOAD_WALL_REPRO, LOAD_WALL_UNCONFIRMED])
def test_unchecked_load_wall_gets_fixed_precheck_without_emergency(
    no_llm, monkeypatch, mode, question
):
    seen = []

    async def read(text, history, **kwargs):
        seen.append(text)

    monkeypatch.setattr(context, "read", read)
    ans = _run(question, mode)
    assert seen == ([question] if mode == "llm" else [])
    assert [x.text for s in ans.sections for x in s.sentences] == list(hazard.LOAD_WALL_NOTICE)
    assert "확인하기 전에는" in ans.plain() and "철거하거나 절단하지 마세요" in ans.plain()
    assert "119" not in ans.plain() and templates.SAFETY_AFTER not in ans.plain()
    assert ans.trace.parts == ["structure_check"] and not ans.trace.prompts
    assert not (ans.unknown or ans.calc or ans.cards or ans.ask or ans.failed)
    assert no_llm == []


def test_load_wall_precheck_keeps_original_when_context_rewrites_question(no_llm, monkeypatch):
    async def read(text, history, **kwargs):
        return context.Read(
            "거실 벽 철거 여부를 알고 싶어요.",
            GateResult(route="trade", trades=["demolition"], source="context"),
        )

    monkeypatch.setattr(context, "read", read)
    ans = _run(LOAD_WALL_REPRO, "llm")
    assert [x.text for s in ans.sections for x in s.sentences] == list(hazard.LOAD_WALL_NOTICE)
    assert ans.trace.parts == ["structure_check"] and no_llm == []


@pytest.mark.parametrize(
    ("said", "danger", "want"),
    [
        (" 두꺼비집이 계속 내려가고 콘센트가 뜨거워요.", "electric", ELEC),
        (" 천장이 심하게 처지고 기둥이 흔들려요.", "collapse", FALL),
    ],
)
@pytest.mark.parametrize("wall_question", [LOAD_WALL_REPRO, LOAD_WALL_UNCONFIRMED])
def test_context_detected_emergency_precedes_load_wall_precheck(
    no_llm, monkeypatch, said, danger, want, wall_question
):
    question = wall_question + said
    assert hazard.load_wall_precheck(question)
    assert not hazard.notices(question)
    seen = []

    async def read(text, history, **kwargs):
        seen.append(text)
        return context.Read(text, GateResult(route="guide", source="context"), danger=(danger,))

    monkeypatch.setattr(context, "read", read)
    ans = _run(question, "llm")
    assert seen == [question]
    _only(ans, want)
    assert ans.trace.parts == ["safety"] and no_llm == []


def test_context_resolved_load_wall_gets_same_precheck(no_llm, monkeypatch):
    async def read(text, history, **kwargs):
        return context.Read(
            LOAD_WALL_REPRO,
            GateResult(route="trade", trades=["demolition"], source="context"),
        )

    monkeypatch.setattr(context, "read", read)
    ans = _run("그럼 바로 철거해도 되나요?", "llm")
    assert [x.text for s in ans.sections for x in s.sentences] == list(hazard.LOAD_WALL_NOTICE)
    assert ans.trace.parts == ["structure_check"] and no_llm == []


@pytest.mark.parametrize("mode", ["free", "llm"])
@pytest.mark.parametrize(
    ("wall_question", "emergency", "want"),
    [
        (LOAD_WALL_REPRO, " 지금 벽이 무너지고 있어요.", FALL),
        (LOAD_WALL_UNCONFIRMED, " 지금 벽이 무너지고 있어요.", FALL),
        (LOAD_WALL_UNCONFIRMED, " 지금 콘센트에서 불꽃이 튀어요.", ELEC),
    ],
)
def test_actual_emergency_still_takes_priority(no_llm, mode, wall_question, emergency, want):
    ans = _run(wall_question + emergency, mode)
    _only(ans, want)
    assert no_llm == []


def test_ordinary_demolition_keeps_existing_route(monkeypatch):
    def unexpected(*a, **k):
        pytest.fail("일반 철거 질문에는 구조 확인 분기를 쓰지 않는다")

    monkeypatch.setattr(turn, "_load_wall_precheck", unexpected)
    ans = _run("거실 철거는 어떤 순서로 진행해요?")
    assert "structure_check" not in ans.trace.parts


def test_warning_sentence_survives_the_scope_check():
    assert agent_loop.WARN.search("그라인더로 직접 갈거나 깨지 말고 석면 조사부터 받으세요.")
    assert not agent_loop.WARN.search("석면은 걱정하지 마세요.")
    assert not agent_loop.WARN.search("석면 텍스는 직접 뜯어도 돼요.")

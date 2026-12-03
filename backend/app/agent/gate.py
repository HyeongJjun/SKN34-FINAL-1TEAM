"""입구 관문과 LLM 없는 고정 응답. 순서(#72): route.py → intent.py → 낮으면 되묻기."""

from app.agent import intent as intent_model
from app.agent import route
from app.agent.schemas import AgentAnswer, Card, ChatState, Choice, Intent, IntentLabel, Section
from app.config import settings

# 되묻기 선택지. 화면에는 쉬운 말만 보이고, 누르면 의도가 같이 와서 다시 분류하지 않는다
ASK_CHOICES = (
    Choice(text="처음이라 순서를 알고 싶어요", intent="orchestrator"),
    Choice(text="우리 집에 뭘 해야 할지 모르겠어요", intent="trade"),
    Choice(text="금액이 왜 이런지 궁금해요", intent="quote_explanation"),
    Choice(text="공사 날짜가 궁금해요", intent="schedule"),
)
OUT_OF_SCOPE_TEXT = "지금은 아파트 도배와 목공만 도와드려요."


async def gate(state: ChatState) -> dict:
    """버튼처럼 의도가 정해져 오면 그대로 쓰고, 아니면 분류한다. 끝에 프로젝트 유무를 본다.

    waiting은 읽고 비운다. 이번 턴에 되묻는 에이전트만 {"waiting": 자기 라벨}로 다시 넣는다.
    """
    found = state.get("intent") or await classify(state.get("message", ""), state.get("waiting"))
    return {"intent": found and route.need_project(found, state["ctx"]), "waiting": None}


async def classify(message: str, waiting: IntentLabel | None = None) -> Intent | None:
    """학습 모델 → 기다리던 담당 유지 → 신뢰도가 낮으면 None(되묻기).

    끝에 범위 밖이라는 결과를 한 번 더 본다: 도배 · 목공 낱말이 있으면 공정 상담으로 보낸다.
    """
    return route.keep_in_scope(message, await _classify(message, waiting))


async def _classify(message: str, waiting: IntentLabel | None) -> Intent | None:
    threshold = settings.intent_confidence_threshold
    model = intent_model.predict(message)
    kept = route.keep_waiting(waiting, model, threshold)
    if kept is not None:
        return kept
    if model is not None and model.confidence >= threshold:
        return model
    return None


async def fixed_reply(state: ChatState) -> dict:
    """범위 밖이면 안내 문구, 의도를 못 정했으면 되묻기. LLM을 부르지 않는다."""
    intent = state.get("intent")
    if intent is not None and intent.label == "out_of_scope":
        return {"answer": AgentAnswer(sections=[Section(sentences=[OUT_OF_SCOPE_TEXT])])}
    return {
        "answer": AgentAnswer(
            sections=[Section(sentences=["어떤 걸 물어보신 건지 골라 주세요."])],
            cards=[Card(kind="choices", title="궁금한 것", options=list(ASK_CHOICES))],
        )
    }

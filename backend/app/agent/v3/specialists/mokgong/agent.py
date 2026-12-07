"""목공 공통 지식 경로와 승인된 base/R24 상담 경로를 연결한다."""

from __future__ import annotations

import hashlib
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path

from app.agent.v3 import templates
from app.agent.v3.answer import KB, Part, Task, card_allowed, use_card
from app.agent.v3.schemas import Section, Sentence
from app.knowledge import bm25

from . import source_policy, topics

logger = logging.getLogger(__name__)

_MOLDING_WALLPAPER_CHOICE = re.compile(
    r"(?:(?:그럼|그러면) ?)?"
    r"(?P<condition>몰딩(?:의)? ?상태가 ?(?:좋으면|좋은데|괜찮으면|괜찮은데) ?[,，]? ?)?"
    r"(?P<wallpaper>도배(?:만|를)? ?(?:(?:다시|새로) ?)?"
    r"(?:하면|할 ?때(?:도|는)?|하는 ?경우(?:에도|에는)?) ?)?"
    r"(?P<subject>몰딩(?:도|을|은|이)? ?)?"
    r"(?:(?:꼭|반드시) ?)?"
    r"(?:(?:교체해야|바꿔야) ?(?:하나요|하죠|할까요|해요|돼요|되나요)|"
    r"유지해도 ?(?:되나요|돼요|될까요|괜찮나요)) ?[?？]?"
)
MOLDING_DOBAE_CARD = "mokgong.choose.molding-dobae-only"


def molding_wallpaper_match(text: str) -> re.Match[str] | None:
    """공백을 한 번 정리하고 반복 없는 고정 길이 패턴으로 확인한다."""
    return _MOLDING_WALLPAPER_CHOICE.fullmatch(" ".join(text.split()))


def molding_wallpaper_choice(text: str) -> bool:
    """도배는 조건이고 몰딩 교체·유지만 묻는 한 물음인지 확인한다."""
    match = molding_wallpaper_match(text)
    if match and match.group("wallpaper") and (match.group("condition") or match.group("subject")):
        return True
    # 문맥에서 복원한 물음은 배경 조건의 어미가 달라질 수 있다.
    # 마지막 명시적 대상과 기존 교체 판단 물음만 확인하고, 독립 물음은 합치지 않는다.
    from app.agent.v3.gate import JOIN, TRADE_METHOD_ORDER, parts_of

    normalized = " ".join(text.split())
    background, subject, tail = normalized.rpartition("몰딩")
    if not subject or "도배만" not in background.replace(" ", ""):
        return False
    if len(parts_of(normalized)) != 1:
        return False
    if JOIN.search(background) and TRADE_METHOD_ORDER.search(background):
        return False
    target = molding_wallpaper_match(subject + tail)
    return bool(target and target.group("subject") and not target.group("wallpaper"))


_APPROVED_CACHE_SHA256 = "eee168b70680cc4d4c2e41f6cb32efd332160fde14518d49b2c02922238e9972"
_APPROVED_BASE_INDEX_FINGERPRINT = (
    "1db29e1e9b5a600a2d8ab511dc0640450d1cde70787dc21ed42b3257670ca8f2"
)
_EXPECTED_EMBEDDING_MODEL = "text-embedding-3-small"
_EXPECTED_CACHE_COVERAGE = {"total": 2182, "available": 2182}
_APPROVED_ASSET_HASHES = {
    "index_source": "917ddd51f30e76333bf91a3271156d3b61a3c6679d9a85e8397e668882c70311",
    "source_policy_py": "850e9fc1ac444241e81365f5def406e18fb827cbe4426fded1c5a551b8441350",
    "verified_rag_csv": "1dccbae7b95b3066de4c7fa37408dc4d0a6d9c4dd514806474c785601bc15024",
    "source_policy": "d9ab1d96cb112764288b362a25e31f3cc69bf5af86e61e3c75f0da0ba113b17a",
}


@dataclass(frozen=True)
class _ApprovedKnowledge:
    kb: object
    cache: object


@dataclass(frozen=True)
class _Runtime:
    kb: object
    model: object
    search: object
    options: object


def _asset_hashes(root: Path) -> dict[str, str]:
    backend = root / "backend"
    paths = {
        "index_source": backend / "app/agent/v3/specialists/mokgong/engine/index.py",
        "source_policy_py": backend / "app/agent/v3/specialists/mokgong/source_policy.py",
        "verified_rag_csv": backend
        / "app/agent/v3/specialists/mokgong/engine/data/16_mokgong_verified_rag.csv",
        "source_policy": backend / "app/agent/v3/specialists/mokgong/source_policy.json",
    }
    return {
        name: hashlib.sha256(path.read_bytes()).hexdigest().lower() for name, path in paths.items()
    }


@lru_cache(maxsize=2)
def _approved_knowledge(embedding_model: str) -> _ApprovedKnowledge:
    """승인된 로컬 색인과 임베딩만 읽는다. 공급자 호출은 하지 않는다."""
    from app.agent.v3.specialists.mokgong.engine.index import ROOT, build_index
    from app.agent.v3.specialists.mokgong.engine.retrieval import EmbeddingCache

    if embedding_model != _EXPECTED_EMBEDDING_MODEL:
        raise RuntimeError("approved_mokgong_embedding_model_changed")
    if _asset_hashes(ROOT) != _APPROVED_ASSET_HASHES:
        raise RuntimeError("approved_mokgong_source_assets_changed")

    cache_path = ROOT / "evaluation/v3/trades/mokgong/v2_dev/embeddings_001.json"
    if not cache_path.is_file():
        raise RuntimeError("approved_mokgong_embedding_cache_missing")
    cache_sha = hashlib.sha256(cache_path.read_bytes()).hexdigest().lower()
    if cache_sha != _APPROVED_CACHE_SHA256:
        raise RuntimeError("approved_mokgong_embedding_cache_changed")

    kb = build_index()
    if kb.fingerprint != _APPROVED_BASE_INDEX_FINGERPRINT:
        raise RuntimeError("approved_mokgong_index_fingerprint_changed")
    cache = EmbeddingCache.load(cache_path, model=embedding_model, dimensions=1536)
    if cache.coverage(kb) != _EXPECTED_CACHE_COVERAGE:
        raise RuntimeError("approved_mokgong_embedding_cache_coverage_incomplete")
    return _ApprovedKnowledge(kb=kb, cache=cache)


def _build_runtime() -> _Runtime:
    """기존 app.agent.llm 경계와 QA10에서 검증한 색인/검색 조립을 재사용한다."""
    from app.agent.v3.specialists.mokgong.engine.providers import (
        ApiBudget,
        ProjectEmbedder,
        ProjectModel,
        require_live,
    )
    from app.agent.v3.specialists.mokgong.engine.retrieval import LocalSearch
    from app.agent.v3.specialists.mokgong.engine.schemas import ConsultOptions
    from app.agent.v3.specialists.mokgong.engine.search_pipeline import R24Search
    from app.config import settings

    require_live()
    approved = _approved_knowledge(settings.openai_embedding_model)
    budget = ApiBudget(max_generation_calls=3, max_embedding_calls=2)
    model = ProjectModel(budget)
    embedder = ProjectEmbedder(budget)
    search = R24Search(LocalSearch(cache=approved.cache, embedder=embedder.embed_texts))
    options = ConsultOptions(
        strategy="R24",
        max_model_calls=3,
        max_search_calls=2,
        evidence_limit=12,
    )
    return _Runtime(kb=approved.kb, model=model, search=search, options=options)


def _span_offsets(root_question: str, assigned_question: str) -> list[tuple[int, int, str]]:
    """원문에 한 번만 나타나는 정확한 연속 구절만 offset으로 인정한다."""
    if not root_question or not assigned_question:
        raise ValueError("assigned_wood_request_spans_required")
    start = root_question.find(assigned_question)
    if start < 0 or root_question.find(assigned_question, start + 1) >= 0:
        raise ValueError("assigned_wood_request_source_spans_required")
    end = start + len(assigned_question)
    return [(start, end, root_question[start:end])]


def _request_for_task(task: Task):
    from app.agent.v3.specialists.mokgong.engine.schemas import ConsultationState
    from app.agent.v3.specialists.mokgong.engine.stateful_requirements import (
        valid_context_conditions,
    )
    from app.agent.v3.specialists.mokgong.engine.subordinate import (
        WoodAssignedRequest,
        WoodContext,
        WoodRequestSpan,
    )
    from app.agent.v3.trades import BY_CODE, mention_spans, trades_in

    if task.slot and task.value:
        # 슬롯 답변은 기존 Task.search_text 규칙대로 원 질문과 답을 함께 보낸다.
        root_question = task.search_text
        assigned_question = task.search_text
        spans = _span_offsets(root_question, assigned_question)
    elif task.source_question is not None and task.source_spans is not None:
        root_question = task.source_question
        spans = list(task.source_spans)
        assigned_question = "\n".join(quote for _, _, quote in spans)
    else:
        root_question = task.asked or task.text
        assigned_question = task.search_text
        spans = _span_offsets(root_question, assigned_question)
    raw_context = getattr(task, "wood_context", None)
    if raw_context is None:
        raw_context = getattr(task.ctx, "wood_context", None)
    if raw_context is None:
        context = WoodContext()
    elif isinstance(raw_context, WoodContext):
        context = raw_context.model_copy(deep=True)
    else:
        context = WoodContext.model_validate(raw_context)

    # Multi-trade routing keeps only the wood request spans. Retain the other
    # mentioned trade as context for a sequence question without assigning it
    # as a second wood request.
    if "order" in topics.goals(root_question):
        other_codes = [code for code in trades_in(root_question) if code != "mokgong"]
        assigned_ranges = [(start, end) for start, end, _ in spans]
        contextual_trades = [
            BY_CODE[code].ko
            for start, end, code in mention_spans(root_question, other_codes)
            if not any(a <= start and end <= b for a, b in assigned_ranges)
        ]
        if contextual_trades:
            condition = f"함께 언급된 공종 문맥: {', '.join(contextual_trades)}"
            if valid_context_conditions([condition]):
                context.context_conditions = list(
                    dict.fromkeys([*context.context_conditions, condition])
                )

    raw_state = getattr(task, "wood_state", None)
    if raw_state is None:
        raw_state = getattr(task.ctx, "wood_state", None)
    if raw_state is None:
        state = ConsultationState()
    elif isinstance(raw_state, ConsultationState):
        state = raw_state.model_copy(deep=True)
    else:
        state = ConsultationState.model_validate(raw_state)

    return WoodAssignedRequest(
        assigned_trade="mokgong",
        root_question=root_question,
        request_spans=[
            WoodRequestSpan(start_offset=start, end_offset=end, quote=quote)
            for start, end, quote in spans
        ],
        context=context,
        state=state,
    )


def _public_part(output) -> Part:
    """하위 상담의 공개 문장·근거 번호·출처·안내를 Part에 그대로 옮긴다."""
    part = Part(route="trade", trade="mokgong")
    paragraphs = [line for line in output.answer.split("\n\n") if line.strip()]
    if output.status == "failed":
        part.unknown = list(
            dict.fromkeys(
                [*(paragraphs or ["설명을 만들지 못했어요"]), *getattr(output, "notices", ())]
            )
        )
        return part
    if output.status == "no_evidence":
        part.unknown = list(
            dict.fromkeys(
                [
                    *(paragraphs or ["그 부분은 제가 확실하게는 모르겠어요."]),
                    *getattr(output, "notices", ()),
                ]
            )
        )
        return part

    source_numbers = {source.id: index + 1 for index, source in enumerate(output.sources)}
    claim_lines: list[str] = []
    claim_sentences: list[Sentence] = []
    used_ids: list[str] = []
    for claim in output.claims:
        evidence_ids = list(dict.fromkeys(claim.evidence_ids))
        if not evidence_ids or any(
            evidence_id not in source_numbers for evidence_id in evidence_ids
        ):
            raise ValueError("wood_public_claim_citation_mapping_invalid")
        refs = ", ".join(str(source_numbers[evidence_id]) for evidence_id in evidence_ids)
        line = f"{claim.text} [근거 {refs}]"
        if line not in claim_lines:
            claim_lines.append(line)
            claim_sentences.append(Sentence(text=line, cites=evidence_ids))
        used_ids.extend(evidence_ids)

    if paragraphs[: len(claim_lines)] != claim_lines:
        raise ValueError("wood_public_answer_claim_order_mismatch")
    notice_lines = list(
        dict.fromkeys(
            [
                *paragraphs[len(claim_lines) :],
                *(getattr(output, "notices", ()) or ()),
            ]
        )
    )
    sentences = [*claim_sentences, *(Sentence(text=line) for line in notice_lines)]
    if not sentences:
        part.unknown = ["설명을 만들지 못했어요"]
        return part

    source_rows = [
        {
            "ref": source.id,
            "title": source.title,
            "kind": source.source_type,
            "publisher": source.authority,
            "stable_rid": source.stable_rid,
            "edition": source.edition,
            "section": source.section,
            "authority": source.authority,
            "applicability": source.applicability,
        }
        for source in output.sources
    ]
    part.sections.append(
        Section(
            title="[목공]",
            sentences=sentences,
            source="llm",
            route="trade",
            trade="mokgong",
            sources=source_rows,
        )
    )
    part.used_chunks.extend(dict.fromkeys(used_ids))
    return part


async def _run_assigned(request) -> Part:
    import asyncio

    from app.agent.v3.specialists.mokgong.engine.subordinate import (
        consult_assigned_wood,
        prepare_assigned_wood,
    )

    runtime = await asyncio.to_thread(_build_runtime)
    prepared = await prepare_assigned_wood(
        request,
        model=runtime.model,
        options=runtime.options,
    )
    output = await consult_assigned_wood(
        prepared,
        kb=runtime.kb,
        model=runtime.model,
        search=runtime.search,
        options=runtime.options,
    )
    return _public_part(output)


def _common_answer_approved(part: Part, kb: KB, question: str) -> bool:
    """Accept only current reviewed cards or exact-manifest direct extracts."""
    if part.used_cards:
        _, excluded = bm25.policy_of(question)
        for tag in part.used_cards:
            card_id = tag.removeprefix("card:").split("@", 1)[0]
            card = kb.cards.by_id.get(card_id)
            card_trade = getattr(card, "trade", None) if card is not None else None
            if (
                card is None
                or (card_trade and card_trade not in {"mokgong", "common"})
                or card.verified.status not in {"author_checked", "ok"}
                or (card.review_by is not None and card.review_by < date.today())
            ):
                return False
            refs = list(card.cites())
            if not refs or any(
                ref not in kb.ix.by_ref or kb.ix.by_ref[ref].doc.kind in excluded for ref in refs
            ):
                return False
        return True

    if not part.used_chunks:
        return False
    detected = set(topics.topics(question))
    goal = topics.main_goal(question, tuple(detected))
    try:
        return all(
            (item := kb.ix.by_ref.get(ref)) is not None
            and source_policy.extract_allowed(item, question, detected, goal)
            for ref in part.used_chunks
        )
    except FileNotFoundError:
        return False


def run(task: Task, kb: KB, run_common: Callable[[Task, KB], Part]) -> Part:
    """공통 카드 · 계산 답을 먼저 만들고, 네트워크 실행은 run_llm이 맡는다."""
    if (
        task.trades == ["mokgong"]
        and not task.slot
        and not (set(task.policy) - {"my_house"})
        and molding_wallpaper_choice(task.text)
    ):
        card = kb.cards.by_id.get(MOLDING_DOBAE_CARD)
        if card is not None and card.trade == "mokgong":
            part = Part(route="trade", trade="mokgong")
            # 현재 승인 상태·검토 기한·인용 원문을 기존 검증 함수로 확인한다.
            if _common_answer_approved(Part(used_cards=[card.tag]), kb, task.text):
                use_card(part, kb, card, route="trade", trade="mokgong", facts=task.facts)
                if part.sections:
                    refs = ["K913", "K178"]
                    if set(refs) <= set(card.cites()):
                        # 비탈거 마감과 교체 시 접점 보수 근거로 조건부 선택을 안내한다.
                        # 실제 현장 상태나 교체 필요성을 확정하지 않는다.
                        n = len(part.sections)
                        part.add(
                            Section(
                                title="[목공]",
                                route="trade",
                                trade="mokgong",
                                source="template",
                                sentences=[
                                    Sentence(
                                        text="몰딩 상태가 좋고 새 벽지 마감에 지장이 없다면 꼭 교체할 필요는 없어요.",
                                        cites=refs,
                                    )
                                ],
                                sources=[s for s in part.sections[0].sources if s["ref"] in refs],
                            ),
                            card_allowed(kb, card),
                        )
                        if len(part.sections) > n:
                            part.sections.insert(0, part.sections.pop())
                            part.vendor_request = ()  # 결론과 문장별 근거를 함께 보존한다.
                    if "my_house" in task.policy:
                        part.add(
                            templates.section([templates.MY_HOUSE], route="trade", trade="mokgong"),
                            templates.MY_HOUSE,
                        )
                    return part
    return run_common(task, kb)


async def run_llm(task: Task, kb: KB, free: Part) -> Part | None:
    """승인 카드 · 계산 답을 우선하고 네트워크 작업에 부모 취소를 전달한다."""
    from app.config import settings

    if task.ctx.mode != "llm" or not settings.llm_live:
        return free
    if {"price", "period"}.intersection(task.policy):
        return free
    # 이미 검증된 단일 교체 판단 카드는 하위 상담 요청 구성보다 먼저 확정한다.
    # 승인 카드가 없거나 검증이 실패한 경우에는 기존 상담/실패 경로를 유지한다.
    if (
        molding_wallpaper_choice(task.text)
        and free.sections
        and any(tag.startswith(f"card:{MOLDING_DOBAE_CARD}@") for tag in free.used_cards)
        and _common_answer_approved(free, kb, task.text)
    ):
        return free
    try:
        request = _request_for_task(task)
        if _common_answer_approved(free, kb, request.assigned_question):
            return free
        return await _run_assigned(request)
    except Exception as exc:  # noqa: BLE001
        if "assigned_question_not_wood_scope" in str(exc):
            return free
        logger.warning("목공 하위 상담 실패: %s", type(exc).__name__)
        return Part(route="trade", trade="mokgong", unknown=["설명을 만들지 못했어요"])

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import current_user
from app.auth.models import User
from app.db import get_session
from app.quote import service
from app.quote.schemas import MarketIn, MarketOut, MarketPartsOut, StandardOut

router = APIRouter(tags=["견적"])


@router.get(
    "/projects/{project_id}/standard",
    response_model=StandardOut,
    summary="표준견적서 (믿집 계산, 만든 사람 · 관리자)",
)
async def standard(
    project_id: uuid.UUID,
    user: User = Depends(current_user),
    s: AsyncSession = Depends(get_session),
) -> StandardOut:
    return await service.standard_for(s, user, project_id)


@router.post(
    "/standard/market",
    response_model=MarketOut,
    summary="평형(또는 면적)만으로 시장 단가 표준견적서 (로그인 없음 · 저장 안 함)",
)
async def standard_market_calc(body: MarketIn) -> MarketOut:
    """손님 표준견적서 · 홈 견본 · /estimate가 쓴다. DB를 쓰지 않는다."""
    return service.market_guest(body)


@router.get(
    "/projects/{project_id}/standard/market",
    response_model=MarketOut | None,
    summary="내 공사 시장 단가 표준견적서 (전체 공사만, 아니면 null)",
)
async def standard_market(
    project_id: uuid.UUID,
    user: User = Depends(current_user),
    s: AsyncSession = Depends(get_session),
) -> MarketOut | None:
    """화면 표준견적서 창과 AI 칸이 같은 계산(service.market_for)을 읽는다. 남의 것은 404."""
    return await service.market_out_for(s, user, project_id)


@router.get(
    "/projects/{project_id}/standard/market/parts",
    response_model=MarketPartsOut,
    summary="내 공사 공정별 시장 단가 표준견적서와 합계 (전체 공사가 아니면 빈 목록)",
)
async def standard_market_parts(
    project_id: uuid.UUID,
    user: User = Depends(current_user),
    s: AsyncSession = Depends(get_session),
) -> MarketPartsOut:
    """공정 탭: 공정마다 그 공정만 계산한 표준견적서. 남의 공사는 404."""
    return await service.market_parts_out_for(s, user, project_id)

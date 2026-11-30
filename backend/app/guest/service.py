"""로그인 전 표준견적서 계산 (dev-03, C57 · J1).

DB에 쓰지 않고 입력을 로그에 남기지 않는다. 숫자는 가입 뒤 표준견적서와 같은 계산 엔진(calc.dobae.standard_v3 ·
calc.mokgong.quote · calc.floor.quote)이 만든다(화면이 보낸 금액은 믿지 않음). 목공 할 곳 · 바닥재를 골랐으면
가입 뒤처럼 그 공정도 센다(방문은 부분이면 고른 방 수, 전체면 평형으로 어림한 방 + 욕실 수. quote.service.calc_trades와 같음).
지역 · 동 · 희망일 검사는 공사 만들기와 같은 project.schemas.check_home.
"""

from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from app.calc import dobae, floor, market_quote, mokgong, tile
from app.calc.common import FORMULA_VERSION, Line, sum_days, sum_won
from app.calc.quote_diff import budget_fit
from app.calc.space_share import SPACE_SHARE_2026_11, rooms_in, share_of
from app.guest.schemas import GuestLineOut, GuestPartOut, GuestStandardOut, GuestSumOut
from app.project.schemas import HomeInfoIn, check_home
from app.quote import service as quote_service
from app.refprice import market_basis
from app.refprice.book import DOBAE_2026H2, FLOOR_2026H2, MOKGONG_2026H2, TILE_2026H2
from app.refprice.house import HOUSE_2026H2
from app.refprice.wallpaper_market import paper_market
from app.v2 import service as v2_service


def _lines(lines: tuple[Line, ...] | list[Line]) -> list[GuestLineOut]:
    return [
        GuestLineOut(
            key=ln.key,
            name=ln.name,
            qty=ln.qty,
            unit=ln.unit,
            unit_price=ln.unit_price,
            amount=ln.amount,
            state=ln.state,
            basis=ln.basis,
            source=ln.source,
        )
        for ln in lines
    ]


async def standard(data: HomeInfoIn, today: date) -> GuestStandardOut:
    """POST /guest/standard: 기본 정보 → 표준견적서 v3(줄 · 합계 · 예상 일수 · 품 · 예산 안/밖 · 가정).
    지역 밖 · 지난 희망일은 422 invalid(fields)."""
    check_home(data, today)
    h = dobae.HomeV3(
        data.area_m2,
        data.area_basis,
        data.grade,
        data.occupied,
        data.scope,
        tuple(data.spaces),
        tuple(data.faces),
    )
    v = dobae.standard_v3(h, DOBAE_2026H2, paper_market(h.grade), SPACE_SHARE_2026_11, HOUSE_2026H2)
    q = v.quote
    others: list = []  # 도배 밖 공정 계산 결과 (목공 → 타일 → 마루 → 장판)
    if data.mokgong:
        items = tuple(data.mokgong)
        # 방문 개수 · 공간 몫은 가입 뒤 표준견적서(quote.service.mok_doors_share)와 같은 규칙
        if data.mokgong_scope == "partial":
            doors = rooms_in(data.mokgong_spaces)
            share = share_of(data.mokgong_spaces, SPACE_SHARE_2026_11)
        else:
            r, b = market_quote.default_rooms(v.pyeong)
            doors, share = r + b, Decimal(1)
        m = mokgong.quote(
            mokgong.MokgongInput(
                data.area_m2,
                data.area_basis,
                items,
                data.occupied,
                doors=doors if "door" in items else 0,
                share=share,
            ),
            MOKGONG_2026H2,
        )
        others.append(("mokgong", m))
    if data.tile:
        t = tile.quote(
            tile.TileInput(data.area_m2, data.area_basis, tuple(data.tile), data.occupied),
            TILE_2026H2,
        )
        others.append(("tile", t))
    if data.floor:
        f = floor.quote(
            floor.FloorInput(data.area_m2, data.area_basis, data.floor, data.occupied),
            FLOOR_2026H2,
        )
        others.append(("floor", f))
    if data.jangpan:
        j = floor.quote(
            floor.FloorInput(data.area_m2, data.area_basis, "jangpan", data.occupied),
            FLOOR_2026H2,
        )
        others.append(("jangpan", j))
    parts: list[GuestPartOut] = [
        GuestPartOut(trade=t, lines=_lines(x.lines), supply=x.subtotal, vat=x.vat, total=x.total)
        for t, x in others
    ]
    days = q.days
    total = q.total
    sum_out = None
    if others:
        every = [q, *(x for _, x in others)]
        sum_out = GuestSumOut(
            supply=sum_won(x.subtotal for x in every),
            vat=sum_won(x.vat for x in every),
            total=sum_won(x.total for x in every),
        )
        days = sum_days(x.days for x in every)
        total = sum_out.total
    # 화면 금액은 시장 단가(2026-11-30: 부분 공사도 공간 몫으로). 가입 뒤 market-quotes와 같은 계산이에요
    trades = [SimpleNamespace(trade="dobae")]
    if data.mokgong:
        trades.append(SimpleNamespace(trade="mokgong"))
    trades += [x for x in parts if x.trade in quote_service.FLOOR_MARKET]
    market = v2_service.parts_out(
        quote_service.market_parts(
            area_m2=data.area_m2,
            area_basis=data.area_basis,
            pyeong=v.pyeong,
            grade=data.grade,
            trades=trades,
            mok_items=list(data.mokgong) or None,
            part=market_basis.partial_input(
                data.scope, data.spaces, data.faces, data.mokgong_scope, data.mokgong_spaces
            ),
        )
    )
    if market.parts:
        total = market.total  # 예산 안 · 밖도 화면 금액(시장 단가)과 견줘요
    return GuestStandardOut(
        formula_ver=FORMULA_VERSION,
        price_ver=q.version,
        market_ver=v.market_ver,
        share_ver=v.share_ver,
        scope=data.scope,
        area_m2=data.area_m2,
        area_basis=data.area_basis,
        pyeong=v.pyeong,
        lines=_lines(q.lines),
        supply=q.subtotal,
        vat=q.vat,
        total=q.total,
        days=days,
        man_day=q.man_days,
        budget_fit=budget_fit(total, data.budget_won),
        assumptions=list(q.assumptions),
        parts=parts,
        sum=sum_out,
        market=market if market.parts else None,
    )

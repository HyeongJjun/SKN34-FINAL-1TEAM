"""바닥 계산 엔진. DB · HTTP 없이 순수 함수만 본다."""

from decimal import Decimal

import pytest

from app.calc import floor
from app.calc.schedule import TradePlan, lay_out
from app.refprice.book import FLOOR_2026H2
from tests.calc_checks import check_quote

P = FLOOR_2026H2


def q(**kw) -> floor.FloorQuote:
    base = {
        "area_m2": Decimal("84.9"),
        "area_basis": "supply",
        "kind": "maru",
        "occupied": False,
    }
    return floor.quote(floor.FloorInput(**(base | kw)), P)


def amounts(r: floor.FloorQuote) -> dict[str, int | None]:
    return {ln.key: ln.amount for ln in r.lines}


def test_lay_prices_are_standard_labor_times_h2_wages():
    # 내장공 258,904 · 보통인부 172,698 (2026 하반기), 마루는 공구손료 2%
    assert P.lay == {"deco": 17_263, "maru": 14_086}


def test_maru_32_pyeong_supply():
    r = q()
    # 공급 84.9 ÷ 1.2 = 전용 70.8 → × 0.85 = 60.2㎡, 자재 × 1.1 = 66.2㎡
    assert r.floor_m2 == Decimal("60.2")
    a = amounts(r)
    assert a["maru"] == 847_977  # 60.2 × 14,086
    assert a["maru_mat"] == 2_317_000  # 66.2 × 35,000
    assert r.subtotal == 3_164_977 and r.total == 3_481_475
    assert r.man_days == Decimal("2.5")  # 60.2 × 0.04 = 2.4 → 0.5 단위 올림
    check_quote(r)


@pytest.mark.parametrize("kind", floor.KINDS)
def test_every_kind_keeps_quote_rules(kind):
    for occupied in (False, True):
        r = q(kind=kind, occupied=occupied)
        check_quote(r)
        keys = [ln.key for ln in r.lines]
        assert keys[:2] == [kind, f"{kind}_mat"]
        # 철거 · 수평 보수 · 폐기물은 실측 후, 짐 있는 집만 짐 이동 줄
        later = {ln.key for ln in r.lines if ln.state == "after_visit"}
        assert later == {"remove_floor", "level", "waste"} | ({"moving"} if occupied else set())


def test_exclusive_area_is_not_converted():
    r = q(area_m2=Decimal("70.8"), area_basis="exclusive")
    assert r.floor_m2 == Decimal("60.2")
    assert not any("환산" in a for a in r.assumptions)


def test_maru_waits_a_day_for_glue():
    steps = {s.key: s.half_days for s in q(kind="maru").steps}
    assert steps["cure"] == 2
    assert "cure" not in {s.key for s in q(kind="deco").steps}


def test_bad_input():
    with pytest.raises(ValueError):
        q(area_m2=Decimal(0))
    for bad in ("tile", "jangpan"):  # 장판은 준비 중
        with pytest.raises(ValueError):
            q(kind=bad)


def test_plan_dries_after_floor_that_follows_dobae():
    """도배 뒤에 바닥이 오면 건조는 바닥이 끝난 다음 날부터(바닥 일하는 날을 건조가 덮지 않는다)"""
    from datetime import date

    from app.calc.common import Step

    dobae = TradePlan("dobae", [Step("work", "도배", 4)], 4)
    fl = TradePlan("floor", q().steps, 2)
    plan = lay_out([dobae, fl], date(2026, 12, 7))
    work = {b.trade: b for b in plan.blocks if b.kind == "work"}
    dry = next(b for b in plan.blocks if b.kind == "dry")
    assert work["floor"].start > work["dobae"].end
    assert dry.start > work["floor"].end
    floor_days = [t for t in plan.days if work["floor"].start <= t.day <= work["floor"].end]
    assert all(t.kind in ("work", "off") and t.trade in ("floor", None) for t in floor_days)

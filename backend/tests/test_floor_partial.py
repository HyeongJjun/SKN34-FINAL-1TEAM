"""마루 부분 공사(#276): 고른 공간 바닥 몫만큼 표준견적서 금액이 줄고, 화면 · '몇 %' 기준 · 손님 계산이 같은 값.
전체 공사는 예전과 같은 금액이에요."""

from decimal import Decimal

import pytest

from app.calc import floor, market_quote
from app.calc.space_share import FLOOR_SHARE_2026_12, share_of
from app.refprice.book import FLOOR_2026H2
from app.refprice.market_basis import BOOK, partial_input
from tests.helpers import signup
from tests.test_basis_matches_screen import basis, screen_standard
from tests.test_v3_project_home import HOME, PART, create

FLOOR_PART = {"floor": "maru", "floor_scope": "partial", "floor_spaces": ["living", "kitchen"]}


def test_floor_share_table():
    """바닥 몫: 현관(타일)은 없고, 다 고르면 1"""
    assert "entry" not in FLOOR_SHARE_2026_12.share
    assert share_of(FLOOR_SHARE_2026_12.share, FLOOR_SHARE_2026_12) == 1
    assert share_of(["living", "kitchen"], FLOOR_SHARE_2026_12) == Decimal("0.43")


def test_market_floor_share():
    """시장 단가 견적: 몫을 비우면 예전 그대로, 몫이 있으면 까는 평 · 품이 줄고 운송비는 그대로"""
    base = market_quote.Input(Decimal(30), 3, 2, dobae=False, mokgong=False, floor="kang")
    full = market_quote.build(base, BOOK)
    one = market_quote.build(
        market_quote.Input(Decimal(30), 3, 2, False, False, floor="kang", floor_share=Decimal(1)),
        BOOK,
    )
    half = market_quote.build(
        market_quote.Input(
            Decimal(30), 3, 2, False, False, floor="kang", floor_share=Decimal("0.5")
        ),
        BOOK,
    )
    assert one.total == full.total
    assert half.total < full.total
    fl, fh = full.trades[0].lines, half.trades[0].lines
    assert fh[0].qty < fl[0].qty  # 까는 평
    assert fh[-1].amount == fl[-1].amount  # 운송비 한 번
    with pytest.raises(ValueError):
        market_quote.build(
            market_quote.Input(
                Decimal(30), 3, 2, False, False, floor="kang", floor_share=Decimal(0)
            ),
            BOOK,
        )


def test_small_partial_floor_keeps_tenth():
    """부분 마루는 평을 소수 한 자리로: 114㎡ 안방(5.6평)을 6평으로 올리지 않아요. 전체는 예전처럼 정수"""
    from app.refprice.market_basis import _quote

    part = partial_input(None, (), (), None, (), "partial", ("master",))
    std = floor.quote(
        floor.FloorInput(Decimal("114.0"), "supply", "maru", False, part["floor_share"]),
        FLOOR_2026H2,
    )
    screen = _quote("floor", "114.0", "supply", None, None, part).trades[0].lines[0].qty
    assert screen == std.lines[0].qty == Decimal("5.6")
    whole = _quote("floor", "114.0", "supply", None, None, {}).trades[0].lines[0].qty
    assert whole == whole.to_integral_value()


def test_partial_note_in_one_sentence():
    """부분 공사 근거는 까는 양 문장 하나에 고른 곳 몫까지 적어요(따로 줄을 더하지 않음)"""
    a = Decimal("84.0")
    q = floor.quote(floor.FloorInput(a, "supply", "maru", False, Decimal("0.43")), FLOOR_2026H2)
    said = [x for x in q.assumptions if "까는 양" in x]
    assert len(said) == 1 and "× 고른 곳 43%" in said[0]
    full = floor.quote(floor.FloorInput(a, "supply", "maru", False), FLOOR_2026H2)
    assert not any("고른 곳" in x for x in full.assumptions)


@pytest.mark.parametrize("kind", ["maru", "deco"])
def test_calc_floor_share(kind):
    """표준견적서(계산 엔진): 몫을 비우면 예전 그대로, 몫이 있으면 줄어요(데코타일 공공 기준도)"""
    a = Decimal("84.0")
    full = floor.quote(floor.FloorInput(a, "supply", kind, False), FLOOR_2026H2)
    one = floor.quote(floor.FloorInput(a, "supply", kind, False, Decimal(1)), FLOOR_2026H2)
    part = floor.quote(floor.FloorInput(a, "supply", kind, False, Decimal("0.4")), FLOOR_2026H2)
    assert one.total == full.total
    assert part.total < full.total
    assert part.lines[0].qty < full.lines[0].qty
    with pytest.raises(ValueError):
        floor.quote(floor.FloorInput(a, "supply", kind, False, Decimal("1.2")), FLOOR_2026H2)


def test_partial_input_floor():
    assert partial_input(None, (), (), None, (), "full", ()) == {}
    got = partial_input(None, (), (), None, (), "partial", ("master",))
    assert got == {"floor_share": Decimal("0.18")}


@pytest.mark.parametrize(
    "body",
    [
        {**HOME, "floor": "maru", "floor_scope": "partial"},  # 공간 없음
        {**HOME, "floor_scope": "partial", "floor_spaces": ["living"]},  # 자재 없음
        {**HOME, "floor": "maru", "floor_spaces": ["living"]},  # 전체인데 공간
        {**HOME, **FLOOR_PART, "floor_spaces": ["entry"]},  # 현관은 마루 아님
        {**HOME, **FLOOR_PART, "floor_spaces": ["living", "living"]},
    ],
)
def test_bad_floor_scope_is_422(api, body):
    assert api.post("/guest/standard", json=body).status_code == 422


NO_DOBAE = {"dobae": False, "grade": None}
MOK_FULL = {"mokgong": ["molding", "base"]}
MOK_PART = {**MOK_FULL, "mokgong_scope": "partial", "mokgong_spaces": ["master"]}

CASES = {
    "도배 전체 + 마루 부분": {**HOME, **FLOOR_PART},
    "도배 부분 + 마루 부분": {**PART, **FLOOR_PART},
    "마루 부분만": {**HOME, **NO_DOBAE, **FLOOR_PART},
    "목공 부분 + 마루 부분": {**HOME, **NO_DOBAE, **MOK_PART, **FLOOR_PART},
    "목공 전체 + 마루 부분": {**HOME, **NO_DOBAE, **MOK_FULL, **FLOOR_PART},
    "목공 전체 + 도배 전체 + 마루 부분": {**HOME, **MOK_FULL, **FLOOR_PART},
    "목공 전체 + 도배 부분 + 마루 부분": {**PART, **MOK_FULL, **FLOOR_PART},
    "목공 부분 + 도배 전체 + 마루 부분": {**HOME, **MOK_PART, **FLOOR_PART},
    "목공 부분 + 도배 부분 + 마루 부분": {**PART, **MOK_PART, **FLOOR_PART},
}


@pytest.mark.parametrize("name", list(CASES))
def test_floor_partial_screen_basis_guest_same(api, name):
    """마루 부분 공사: 저장 · 화면 표준견적서 · '몇 %' 기준 · 손님 계산이 같은 마루 금액이고 전체보다 적어요"""
    signup(api)
    body = {**CASES[name], "start_date": None}
    p = create(api, body)
    assert p.status_code == 201, p.text
    p = p.json()
    assert p["home"]["floor_scope"] == "partial"
    assert sorted(p["home"]["floor_spaces"]) == ["kitchen", "living"]
    pid = p["id"]

    g = api.post("/guest/standard", json=body)
    assert g.status_code == 200, g.text
    guest = {x["trade"]: x["quote"]["total"] for x in g.json()["market"]["parts"]}
    want = {"floor"}
    if body.get("dobae", True):
        want.add("dobae")
    if body.get("mokgong"):
        want.add("mokgong")
    assert set(guest) == want
    for trade in want:  # 같이 고른 도배 · 목공도 화면 · 기준 · 손님이 같은 금액
        s = screen_standard(api, pid, trade)
        assert basis(api, pid, trade) == s == guest[trade], trade
    screen = guest["floor"]

    whole = {**body, "floor_scope": "full", "floor_spaces": []}
    gw = api.post("/guest/standard", json=whole).json()
    assert screen < {x["trade"]: x["quote"]["total"] for x in gw["market"]["parts"]}["floor"]

    st = api.get(f"/projects/{pid}/standard").json()
    fl = next(t for t in st["trades"] if t["trade"] == "floor")
    gp = next(x for x in g.json()["parts"] if x["trade"] == "floor")
    assert fl["total"] == gp["total"]  # 표준견적서(계산 엔진) 마루 줄도 손님과 같음


def test_patch_floor_back_to_full(api):
    """부분 → 전체로 고치면 공간 연결이 없어지고 금액이 전체로 돌아와요"""
    signup(api)
    p = create(api, {**HOME, **FLOOR_PART}).json()
    pid = p["id"]
    part = screen_standard(api, pid, "floor")
    r = api.patch(f"/projects/{pid}", json={**HOME, "floor": "maru"})
    assert r.status_code == 200, r.text
    assert r.json()["home"]["floor_scope"] == "full" and r.json()["home"]["floor_spaces"] == []
    assert screen_standard(api, pid, "floor") > part

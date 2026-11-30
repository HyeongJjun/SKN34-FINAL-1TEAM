"""가견적 · 견적서 '표준견적서보다 몇 %'의 기준 = 화면이 보여 주는 그 공정 표준견적서(#252 리뷰).
도배 · 목공 한쪽이라도 부분 공사이거나 목공만 하는 공사는 화면이 공공 기준이라, 기준도 공공 기준이에요."""

import pytest

from app.refprice.market_basis import screen_market
from tests.helpers import signup
from tests.test_project import body as v2_body
from tests.test_v3_project_home import HOME, PART, create

MOK_PART = {"mokgong_scope": "partial", "mokgong_spaces": ["master", "living"]}


@pytest.mark.parametrize(
    ("trades", "dobae", "mok", "want"),
    [
        ({"dobae"}, "full", None, True),
        ({"dobae"}, "partial", None, False),
        ({"dobae", "mokgong"}, "full", "full", True),
        ({"dobae", "mokgong"}, "full", "partial", False),  # 리뷰가 본 경우
        ({"dobae", "mokgong"}, "partial", "full", False),  # 같은 원인 반대쪽
        ({"mokgong"}, None, "full", False),  # 목공만: 화면은 공공 기준
        ({"mokgong"}, None, "partial", False),
    ],
)
def test_screen_market_rule(trades, dobae, mok, want):
    assert screen_market(trades, dobae, mok) is want


def screen_standard(api, pid: str, trade: str) -> int:
    """화면이 고르는 그 공정 표준견적서 금액(frontend boardLink.stdSource · lib/api/quote.ts와 같은 규칙):
    공정이 둘이면 공정별 시장 단가가 모든 공정에 있을 때만 그 값, 하나면 시장 단가 견적이 있으면 그 값, 아니면 공공 기준"""
    st = api.get(f"/projects/{pid}/standard").json()
    public = {t["trade"]: t["total"] for t in st["trades"]}
    if len(public) > 1:
        parts = {
            x["trade"]: x["quote"]["total"]
            for x in api.get(f"/v2/projects/{pid}/market-quotes").json()["parts"]
        }
        return parts[trade] if set(parts) == set(public) else public[trade]
    market = api.get(f"/v2/projects/{pid}/market-quote").json()
    return market["total"] if market else public[trade]


def basis(api, pid: str, trade: str) -> int:
    r = api.get(f"/projects/{pid}/vendors", params={"trade": trade})
    assert r.status_code == 200, r.text
    return r.json()["standard_total"]


CASES = {
    "도배 전체": (HOME, ["dobae"]),
    "도배 부분": (PART, ["dobae"]),
    "도배 · 목공 전체": ({**HOME, "mokgong": ["molding", "base"]}, ["dobae", "mokgong"]),
    "도배 전체 + 목공 부분": (
        {**HOME, "mokgong": ["door", "molding"], **MOK_PART},
        ["dobae", "mokgong"],
    ),
    "도배 부분 + 목공 전체": ({**PART, "mokgong": ["molding", "base"]}, ["dobae", "mokgong"]),
}


@pytest.mark.parametrize("name", list(CASES))
def test_vendor_basis_equals_screen_standard(api, name):
    body, trades = CASES[name]
    signup(api, "basis@mitjip.test")
    r = create(api, body)
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    for t in trades:
        assert basis(api, pid, t) == screen_standard(api, pid, t), (name, t)


def test_mokgong_only_basis_equals_screen_standard(api):
    """목공만 하는 공사: 화면은 공공 기준 표준견적서라 % 기준도 공공 기준(시장 단가로 세던 것)"""
    signup(api, "mok-only@mitjip.test")
    r = create(api, v2_body(trades={"mokgong": {"spaces": ["a"], "items": ["molding", "base"]}}))
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    assert api.get(f"/v2/projects/{pid}/market-quote").json() is None
    assert basis(api, pid, "mokgong") == screen_standard(api, pid, "mokgong")


def test_reviewed_case_dobae_basis_is_public_standard(api):
    """리뷰 재현: 도배 전체 + 목공 부분이면 도배 % 기준이 화면 도배 표준견적서(공공 기준)와 같고, 시장 단가보다 작아요"""
    signup(api, "review@mitjip.test")
    pid = create(api, {**HOME, "mokgong": ["door", "molding"], **MOK_PART}).json()["id"]
    st = {t["trade"]: t["total"] for t in api.get(f"/projects/{pid}/standard").json()["trades"]}
    assert basis(api, pid, "dobae") == st["dobae"]
    signup(api, "dobae-full@mitjip.test")
    full = create(api, HOME).json()["id"]
    assert basis(api, full, "dobae") > st["dobae"]  # 도배만 전체면 시장 단가(더 큼)

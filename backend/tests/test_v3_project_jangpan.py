"""장판 공정: v3 기본 정보에 장판(jangpan)을 고르면 공사가 장판 공정을 가진다(시장 실견적).
한 공사에 바닥은 마루 · 장판 중 하나만(요청 두 길 422 · DB 부분 고유 인덱스). 공사 순서는 도배 → 장판."""

import asyncpg
import pytest

from tests.conftest import query
from tests.helpers import signup
from tests.test_v3_project_home import HOME, create

JANGPAN = {**HOME, "jangpan": True}


def test_home_with_jangpan_makes_jangpan_trade(api):
    signup(api)
    r = create(api, JANGPAN)
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["trades"]["jangpan"] == {} and p["home"]["jangpan"] is True
    st = api.get(f"/projects/{p['id']}/standard").json()
    assert [t["trade"] for t in st["trades"]] == ["dobae", "jangpan"]
    keys = [ln["key"] for ln in st["trades"][1]["lines"]]
    assert keys[:4] == ["jangpan", "labor", "meal", "ship"]


def test_jangpan_and_maru_together_is_422(api):
    r = api.post("/guest/standard", json={**JANGPAN, "floor": "maru"})
    assert r.status_code == 422


def test_guest_jangpan_matches_member(api):
    signup(api)
    home = {**JANGPAN, "start_date": None, "mokgong": ["molding"]}
    g = api.post("/guest/standard", json=home).json()
    assert [x["trade"] for x in g["parts"]] == ["mokgong", "jangpan"]
    p = create(api, home).json()
    st = api.get(f"/projects/{p['id']}/standard").json()
    assert g["sum"]["total"] == st["total"] and g["days"] == st["days"]


def test_patch_can_drop_jangpan(api):
    signup(api)
    p = create(api, JANGPAN).json()
    r = api.patch(f"/projects/{p['id']}", json=HOME)
    assert r.status_code == 200, r.text
    assert r.json()["trades"]["jangpan"] is None and r.json()["home"]["jangpan"] is False


def test_old_body_with_maru_and_jangpan_is_422(api):
    """옛 몸통(ProjectCreate)으로 고칠 때도 마루 · 장판을 함께 보내면 422"""
    signup(api)
    p = create(api, JANGPAN).json()
    body = {
        "sido": p["sido"],
        "sgg": p["sgg"],
        "size": {"basis": p["size"]["basis"], "m2": p["size"]["m2"]},
        "when": {"kind": "unknown"},
        "occupied": p["occupied"],
        "spaces": [{"key": "a", "name": "거실"}],
        "trades": {
            "dobae": {"spaces": ["a"], "grade": "basic"},
            "floor": {"kind": "maru"},
            "jangpan": {},
        },
    }
    r = api.patch(f"/projects/{p['id']}", json=body)
    assert r.status_code == 422, r.text


def test_db_keeps_one_floor_per_project(api):
    """요청 검사를 지나도(동시 요청 등) DB가 한 공사에 마루 · 장판 줄을 하나만 둔다"""
    signup(api)
    p = create(api, JANGPAN).json()
    with pytest.raises(asyncpg.UniqueViolationError):
        query(
            "insert into project_trades (project_id, trade, items) values ($1, 'floor', '{maru}')",
            __import__("uuid").UUID(p["id"]),
        )


def test_market_parts_include_floor_trades(api):
    """공정별 시장 단가 표준견적서(market-quotes)에 장판 · 마루도 들어가요.
    강마루 · 장판 금액은 상담 바닥 참고 금액(floor_quotes)과 같은 계산이고, 데코타일은 표준견적서 그대로예요"""
    from decimal import Decimal

    from app.quote.service import floor_quotes

    signup(api)
    ref = {k: q.total for k, _, q, _ in floor_quotes(Decimal(str(HOME["area_m2"])), "supply")}
    cases = (
        (JANGPAN, "jangpan", "sheet32", "1101-sheet32"),
        ({**HOME, "floor": "maru"}, "floor", "kang", "1101-kang"),
    )
    for home, trade, kind, item in cases:
        p = create(api, home).json()
        parts = api.get(f"/v2/projects/{p['id']}/market-quotes").json()
        got = {x["trade"]: x["quote"]["total"] for x in parts["parts"]}
        assert set(got) == {"dobae", trade}
        assert got[trade] == ref[kind] and parts["total"] == sum(got.values())
        q = next(x["quote"] for x in parts["parts"] if x["trade"] == trade)
        assert q["trades"][0]["key"] == trade
        assert [ln["item"] for ln in q["trades"][0]["lines"]][:2] == [item, "1109"]

    p = create(api, {**HOME, "floor": "deco"}).json()
    parts = api.get(f"/v2/projects/{p['id']}/market-quotes").json()
    st = api.get(f"/projects/{p['id']}/standard").json()
    std = next(t for t in st["trades"] if t["trade"] == "floor")
    assert (
        next(x["quote"]["total"] for x in parts["parts"] if x["trade"] == "floor") == std["total"]
    )

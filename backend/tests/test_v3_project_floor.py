"""마루 공정: v3 기본 정보에 마루 자재(floor)를 같이 받으면 공사가 도배 · 바닥 공정으로 만들어진다.
고치기에서 빼면 마루 공정이 없어지고, 손님 계산도 가입 뒤처럼 마루를 센다. 모르는 자재 · 장판은 422."""

from tests.helpers import signup
from tests.test_v3_project_home import HOME, create

FLOOR = {**HOME, "floor": "maru"}
ALL = {**HOME, "mokgong": ["molding"], "floor": "deco", "tile": ["entry", "balcony"]}


def test_home_with_floor_makes_floor_trade(api):
    signup(api)
    r = create(api, FLOOR)
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["trades"]["floor"] == {"kind": "maru"}
    assert p["home"]["floor"] == "maru"

    st = api.get(f"/projects/{p['id']}/standard").json()
    assert [t["trade"] for t in st["trades"]] == ["floor", "dobae"]  # 공사 순서: 마루 → 도배
    fl = st["trades"][0]
    assert [ln["key"] for ln in fl["lines"]][:4] == [
        "maru",
        "labor",
        "meal",
        "ship",
    ]  # 시장 견적 꼴
    assert st["total"] == sum(t["total"] for t in st["trades"])


def test_three_trades_in_order(api):
    signup(api)
    p = create(api, ALL).json()
    st = api.get(f"/projects/{p['id']}/standard").json()
    assert [t["trade"] for t in st["trades"]] == ["mokgong", "tile", "floor", "dobae"]


def test_patch_can_drop_floor(api):
    signup(api)
    p = create(api, FLOOR).json()
    r = api.patch(f"/projects/{p['id']}", json=HOME)
    assert r.status_code == 200, r.text
    assert r.json()["trades"]["floor"] is None and r.json()["home"]["floor"] is None
    st = api.get(f"/projects/{p['id']}/standard").json()
    assert [t["trade"] for t in st["trades"]] == ["dobae"]


def test_guest_matches_member(api):
    """손님 계산 합계 · 일수 = 가입 뒤 표준견적서 합계 · 일수"""
    signup(api)
    for home in (FLOOR, ALL, {**HOME, "floor": "deco", "occupied": True}):
        home = {**home, "start_date": None}
        g = api.post("/guest/standard", json=home)
        assert g.status_code == 200, g.text
        g = g.json()
        assert g["parts"][-1]["trade"] == "floor"
        p = create(api, home)
        assert p.status_code == 201, p.text
        st = api.get(f"/projects/{p.json()['id']}/standard").json()
        assert (g["sum"]["supply"], g["sum"]["vat"], g["sum"]["total"]) == (
            st["supply"],
            st["vat"],
            st["total"],
        )
        assert g["days"] == st["days"]


def test_unknown_floor_kind_is_422(api):
    for bad in ("tile", "jangpan"):  # 장판은 준비 중
        r = api.post("/guest/standard", json={**HOME, "floor": bad})
        assert r.status_code == 422


def test_plan_puts_floor_before_dobae(api):
    signup(api)
    p = create(api, FLOOR).json()
    r = api.get(f"/projects/{p['id']}/plan")
    assert r.status_code == 200, r.text
    work = [b for b in r.json()["blocks"] if b["kind"] == "work"]
    assert [b["trade"] for b in work] == ["floor", "dobae"]
    assert work[1]["start"] > work[0]["end"]


def test_patch_with_old_body_keeps_floor(api):
    """표준견적서의 벽지 바꾸기(옛 몸통 ProjectCreate)로 고쳐도 바닥 공정이 남는다"""
    signup(api)
    p = create(api, FLOOR).json()
    body = {
        "sido": p["sido"],
        "sgg": p["sgg"],
        "size": {"basis": p["size"]["basis"], "m2": p["size"]["m2"]},
        "when": {"kind": "unknown"},
        "occupied": p["occupied"],
        "spaces": [{"key": sp["id"], "name": sp["name"]} for sp in p["spaces"]]
        or [{"key": "a", "name": "거실"}],
        "trades": {
            "dobae": {"spaces": [sp["id"] for sp in p["spaces"]] or ["a"], "grade": "economy"},
            "floor": p["trades"]["floor"],
        },
    }
    r = api.patch(f"/projects/{p['id']}", json=body)
    assert r.status_code == 200, r.text
    assert r.json()["trades"]["floor"] == {"kind": "maru"}

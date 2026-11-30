"""장판 공정: v3 기본 정보에 장판(jangpan)을 고르면 공사가 장판 공정을 가진다(시장 실견적).
마루와 함께는 못 골라요(방마다 나누기는 준비 중). 공사 순서는 도배 → 장판."""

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

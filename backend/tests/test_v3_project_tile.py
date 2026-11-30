"""타일 공정: v3 기본 정보에 타일 할 곳(tile)을 받으면 공사가 타일 공정을 가진다.
공사 순서는 목공 → 타일 → 도배 → 마루. 모르는 할 곳 · 같은 곳 두 번은 422."""

from tests.helpers import signup
from tests.test_v3_project_home import HOME, create

TILE = {**HOME, "tile": ["balcony", "entry"]}


def test_home_with_tile_makes_tile_trade(api):
    signup(api)
    r = create(api, TILE)
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["trades"]["tile"] == {"items": ["balcony", "entry"]}
    assert p["home"]["tile"] == ["balcony", "entry"]
    st = api.get(f"/projects/{p['id']}/standard").json()
    assert [t["trade"] for t in st["trades"]] == ["tile", "dobae"]  # 타일은 도배 전
    keys = [ln["key"] for ln in st["trades"][0]["lines"]]
    assert keys[:4] == ["entry", "entry_mat", "balcony", "balcony_mat"]
    assert "waterproof" in keys  # 베란다는 방수가 실측 후 줄로


def test_bad_tile_spots_are_422(api):
    for bad in (["bath"], ["entry", "entry"]):
        r = api.post("/guest/standard", json={**HOME, "tile": bad})
        assert r.status_code == 422, bad


def test_patch_can_drop_tile(api):
    signup(api)
    p = create(api, TILE).json()
    r = api.patch(f"/projects/{p['id']}", json=HOME)
    assert r.status_code == 200, r.text
    assert r.json()["trades"]["tile"] is None and r.json()["home"]["tile"] == []


def test_plan_puts_tile_before_dobae(api):
    signup(api)
    p = create(api, {**TILE, "floor": "maru"}).json()
    work = [b for b in api.get(f"/projects/{p['id']}/plan").json()["blocks"] if b["kind"] == "work"]
    assert [b["trade"] for b in work] == ["tile", "dobae", "floor"]
    assert work[0]["end"] < work[1]["start"] and work[1]["end"] < work[2]["start"]

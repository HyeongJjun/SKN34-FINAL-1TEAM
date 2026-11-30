"""목공 확정 → 공사 날짜 수락(#206): 목공만 하는 집과 도배 · 목공 집에서 비교 · 확정 · 날짜 · 수락, 409 · 권한."""

import asyncio
import uuid

import pytest

from app.auth.models import User
from app.db import SessionLocal
from app.schedule import service
from app.schedule.schemas import ConfirmIn
from app.shared.clock import today_seoul
from app.shared.errors import AppError
from tests.conftest import query
from tests.helpers import no_surprises, signup, use
from tests.test_deal import confirm
from tests.test_final_plan import BOTH, MOK, accept, proposal_of, propose, visit_of
from tests.test_project import body as project_body
from tests.test_quote_compare import quote
from tests.test_visit_inbox import login
from tests.test_visit_request import SHARE, listed, send
from tests.test_visit_vendors import NOWON_32

TODAY = today_seoul()
MOK_ONLY = {"mokgong": {"spaces": ["a"], "items": ["molding", "base"]}}


def mok_home(api, trades=MOK_ONLY):
    """바름집수리 · 나무결목공에 목공 실측을 요청하고 둘 다 견적서를 낸 집"""
    a = listed(api, "barum@mitjip.test", "바름집수리", trades=["mokgong"])
    b = listed(api, "namu@mitjip.test", "나무결목공", trades=["mokgong"])
    customer = signup(api, "home@mitjip.test")
    r = api.post("/projects", json=project_body(**{**NOWON_32, "trades": trades}))
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    r = send(api, pid, [a, b], trade="mokgong", share_contact_ids=[a], **SHARE)
    assert r.status_code == 201, r.text
    va, vb = (
        str(query("select id from visits where vendor_id = $1", uuid.UUID(x))[0]["id"])
        for x in (a, b)
    )
    login(api, "barum@mitjip.test")
    quote(api, va, 1_200_000)
    login(api, "namu@mitjip.test")
    quote(api, vb, 1_500_000, "included")
    use(api, customer)
    return customer, pid, va, vb


def seen_of(api, pid: str, trade: str = "mokgong") -> dict:
    got = api.get(f"/projects/{pid}/quotes", params={"trade": trade})
    assert got.status_code == 200, got.text
    return {x["visit_id"]: x["seen_ver"] for x in got.json()["vendors"]}


def notes(email: str, kind: str) -> list[str]:
    uid = query("select id from users where email = $1", email)[0]["id"]
    rows = query(
        "select body from notifications where user_id = $1 and kind = $2 order by created_at",
        uid,
        kind,
    )
    return [r["body"] for r in rows]


def test_mokgong_only_confirm_then_dates_accepted(api):
    customer, pid, va, vb = mok_home(api)
    seen = seen_of(api, pid)
    assert set(seen) == {va, vb}  # 목공 비교 칸에 두 업체
    dobae = api.get(f"/projects/{pid}/quotes", params={"trade": "dobae"})
    assert dobae.status_code == 422 and dobae.json()["error"]["code"] == "trade"  # 목공만 하는 집

    r = confirm(api, pid, va, seen[va])
    assert r.status_code == 200, r.text
    d = r.json()["deal"]
    assert (d["trade"], d["status"], d["vendor_name"]) == ("mokgong", "confirmed", "바름집수리")
    assert d["quote"]["total"] == 1_320_000  # 120만 + 부가세 10% (계산 엔진)
    assert r.json()["closed"] == [vb]
    status = {str(x["id"]): x["status"] for x in query("select id, status from visits")}
    assert status == {va: "chosen", vb: "closed"}
    assert [
        x["id"] for x in api.get(f"/projects/{pid}/deals", params={"trade": "mokgong"}).json()
    ] == [d["id"]]
    assert api.get(f"/projects/{pid}/deals", params={"trade": "dobae"}).json() == []
    assert any("목공" in b for b in notes("barum@mitjip.test", "deal_confirmed"))
    assert notes("namu@mitjip.test", "visit_closed") or query(
        "select 1 from notifications n join users u on u.id = n.user_id"
        " where u.email = 'namu@mitjip.test' and n.dedup_key = $1",
        f"visit:{vb}:closed",
    )

    # 업체: 공사 날짜 내기 → 고객 수락
    xid = proposal_of(api, "barum@mitjip.test", d["id"], MOK)
    (row,) = api.get("/vendor/visits", params={"tab": "jobs"}).json()["items"]
    assert (row["deal_id"], row["dates_state"]) == (d["id"], "proposed")
    use(api, customer)
    (t,) = api.get(f"/projects/{pid}/schedule").json()["trades"]
    assert (t["deal"]["trade"], t["dates_state"], t["proposal"]["id"]) == (
        "mokgong",
        "proposed",
        xid,
    )
    ok = accept(api, pid, d["id"], xid, 0)
    assert ok.status_code == 200, ok.text
    (t,) = ok.json()["trades"]
    assert (t["dates_state"], t["deal"]["status"]) == ("scheduled", "scheduled")
    assert (t["deal"]["start_date"], t["deal"]["end_date"]) == (
        MOK[0].isoformat(),
        MOK[1].isoformat(),
    )
    events = query("select from_status, to_status from deal_events order by at")
    assert [(e["from_status"], e["to_status"]) for e in events] == [
        (None, "confirmed"),
        ("confirmed", "scheduled"),
    ]
    assert any("목공" in b for b in notes("barum@mitjip.test", "dates_accepted"))
    final = api.get(f"/projects/{pid}/plan", params={"kind": "final"})
    assert final.status_code == 200 and final.json()["version"] == 1


def test_mokgong_confirm_leaves_dobae_alone(api):
    m = listed(api, "barum@mitjip.test", "바름집수리", trades=["mokgong"])
    a = listed(api, "maru@mitjip.test", "마루와벽")
    customer = signup(api, "home@mitjip.test")
    pid = api.post("/projects", json=project_body(**{**NOWON_32, "trades": BOTH})).json()["id"]
    assert send(api, pid, [a], share_contact_ids=[a], **SHARE).status_code == 201
    assert send(api, pid, [m], trade="mokgong").status_code == 201
    vm, vd = visit_of(pid, "mokgong"), visit_of(pid, "dobae")
    login(api, "barum@mitjip.test")
    quote(api, vm, 1_200_000)
    login(api, "maru@mitjip.test")
    quote(api, vd, 3_080_000)
    use(api, customer)

    r = confirm(api, pid, vm)
    assert r.status_code == 200, r.text
    assert r.json()["closed"] == []  # 목공 확정이 도배 요청을 닫지 않는다
    assert query("select status from visits where id = $1", uuid.UUID(vd))[0]["status"] == "quoted"
    assert seen_of(api, pid, "dobae") == {vd: 1}
    assert confirm(api, pid, vd).status_code == 200  # 도배는 따로 확정


def test_mokgong_confirm_twice_and_old_version_409(api):
    customer, pid, va, vb = mok_home(api)
    login(api, "barum@mitjip.test")
    quote(api, va, 1_250_000, name="고침.pdf")  # 고객이 본 뒤 목공 업체가 다시 올림
    use(api, customer)
    old = confirm(api, pid, va, 1)
    assert old.status_code == 409 and old.json()["error"]["code"] == "quote_changed"
    r = confirm(api, pid, va, 2)
    assert r.status_code == 200 and r.json()["deal"]["quote"]["version"] == 2
    again = confirm(api, pid, vb)
    assert again.status_code == 409 and again.json()["error"]["code"] == "already_chosen"


def test_mokgong_confirm_at_once_only_one_wins(api):
    _, pid, va, vb = mok_home(api)
    seen = seen_of(api, pid)
    me = query("select id from users where email = 'home@mitjip.test'")[0]["id"]

    async def go(vid):
        async with SessionLocal() as s:
            user = await s.get(User, me)
            return await service.confirm(
                s, user, uuid.UUID(pid), uuid.UUID(vid), ConfirmIn(seen_ver=seen[vid]), TODAY
            )

    async def both():
        return await asyncio.gather(go(va), go(vb), return_exceptions=True)

    results = no_surprises(asyncio.run(both()))
    errors = [r for r in results if isinstance(r, AppError)]
    assert len(errors) == 1 and errors[0].status == 409
    assert query("select count(*) n from deals where trade = 'mokgong'")[0]["n"] == 1
    assert query("select count(*) n from visits where status = 'chosen'")[0]["n"] == 1


def test_mokgong_deal_permissions(api):
    customer, pid, va, _vb = mok_home(api)
    did = confirm(api, pid, va).json()["deal"]["id"]
    # 확정 못 받은 목공 업체 · 도배 업체는 남의 공사에 날짜를 못 낸다 (404)
    assert propose(api, "namu@mitjip.test", did, MOK).status_code == 404
    listed(api, "maru@mitjip.test", "마루와벽")
    assert propose(api, "maru@mitjip.test", did, MOK).status_code == 404
    xid = proposal_of(api, "barum@mitjip.test", did, MOK)
    # 업체는 고객 수락을 못 하고(403), 다른 고객은 남의 공사(404)
    assert accept(api, pid, did, xid, 0).status_code == 403
    signup(api, "other@mitjip.test")
    assert accept(api, pid, did, xid, 0).status_code == 404
    use(api, customer)
    assert accept(api, pid, did, xid, 0).status_code == 200


@pytest.mark.parametrize("trade", ["mokgong"])
def test_vendor_without_mokgong_cannot_get_mokgong_request(api, trade):
    a = listed(api, "maru@mitjip.test", "마루와벽")  # 도배만
    signup(api, "home@mitjip.test")
    pid = api.post("/projects", json=project_body(**{**NOWON_32, "trades": MOK_ONLY})).json()["id"]
    r = send(api, pid, [a], trade=trade)
    assert r.status_code == 409 and r.json()["error"]["code"] == "unavailable"  # 목공 안 하는 업체
    assert query("select count(*) n from visits")[0]["n"] == 0

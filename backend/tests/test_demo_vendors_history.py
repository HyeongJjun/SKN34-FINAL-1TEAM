"""목업 업체 지난 공사(#289 리뷰): 견적서 금액이 그 공사 범위(면적 · 짐 · 벽지 · 목공 할 곳 · 마루 자재)를
지금 계산 엔진으로 다시 센 고객 가견적과 같고, 공급가 · 부가세 · 합계가 맞아요."""

import asyncio
import copy
import uuid

from sqlalchemy import select

from app import demo_vendors
from app.calc.common import from_entered
from app.db import SessionLocal
from app.project import service as project_service
from app.quote import service as quote_service
from app.quote.models import VendorQuote
from app.schedule.models import Deal
from app.vendor import service as vendor_service
from tests.conftest import query
from tests.helpers import use
from tests.test_v3_jobs_sweep import finished

DONE = 6  # CI가 빠르게: 업체마다 지난 공사 수


async def mismatches(s) -> tuple[int, list[str]]:
    """목업 업체 끝낸 공사 전부를 지금 계산으로 다시 세어 다른 것. (본 수, 다른 것 목록)"""
    rows = (
        await s.execute(
            select(Deal, VendorQuote)
            .join(VendorQuote, VendorQuote.id == Deal.quote_id)
            .where(Deal.status == "done", Deal.vendor_name.is_not(None))
        )
    ).all()
    bad: list[str] = []
    for d, q in rows:
        p = await project_service.get_out(s, d.project_id)
        v3 = (
            await vendor_service.estimate_v3_for(s, vendor_id=d.vendor_id, project=p, trade=d.trade)
            if d.trade in vendor_service.V3_OF
            else None
        )
        if v3 is not None:  # 도배 · 목공 v3 단가 업체
            want, tax = v3.total, v3.tax_kind
        else:
            lines = next(t.lines for t in quote_service.calc_trades(p) if t.trade == d.trade)
            cp = (await vendor_service.confirmed_prices(s, [d.vendor_id], d.trade))[d.vendor_id]
            e = vendor_service.estimate_out(
                d.trade, lines, cp.prices, grade=None, tax_kind=cp.tax_kind, sources={}
            )
            want, tax = e.total, cp.tax_kind
        money = (
            from_entered(q.entered_amount, "exempt")
            if tax == "exempt"
            else from_entered(
                q.entered_amount, "included", **({"rate": 0} if tax == "simplified" else {})
            )
        )
        if (
            q.entered_amount != want
            or q.supply + q.vat != q.total
            or (q.supply, q.vat, q.total) != (money.supply, money.vat, money.total)
        ):
            bad.append(f"{d.vendor_name} {d.trade} {q.entered_amount} != {want}")
    return len(rows), bad


def _small_spec() -> dict:
    spec = copy.deepcopy(demo_vendors.load_spec())
    for v in spec["vendors"]:
        h = v["history"]
        h["done"] = min(h["done"], DONE)
        h["stars"] = [min(h["done"], 3), 0, 0, 0, 0] if h["done"] else [0, 0, 0, 0, 0]
        v["calendar"] = None
    return spec


def test_history_quotes_follow_each_job(api):
    from app.demo import demo_password

    made = asyncio.run(demo_vendors.build(demo_password(), spec=_small_spec()))
    assert made["vendors"] == 12 and made["jobs"] > 0

    async def go():
        async with SessionLocal() as s:
            return await mismatches(s)

    n, bad = asyncio.run(go())
    assert n == made["jobs"] and bad == [], bad[:5]


def test_history_done_events_match_inbox_and_undo(api):
    from app.demo import demo_password

    # 시연 계정이 아닌 정상 공사는 시연 데이터를 되돌려도 그대로 남아요.
    customer, pid, did, _ = finished(api)
    use(api, customer)
    assert (
        api.post(f"/projects/{pid}/deals/{did}/check", json={"result": "done"}).status_code == 200
    )
    normal_events = query(
        "select * from deal_events where deal_id = $1 order by id", uuid.UUID(did)
    )
    assert sum(e["to_status"] == "done" for e in normal_events) == 1

    password = demo_password()
    spec = _small_spec()
    made = asyncio.run(demo_vendors.build(password, spec=spec))

    def history_events():
        return query(
            "select d.id, u.email, d.done_posted_at, p.owner_id, e.id event_id,"
            " e.at, e.from_status, e.to_status, e.code, e.by_id"
            " from deals d join projects p on p.id = d.project_id"
            " join users u on u.id = d.vendor_id"
            " left join deal_events e on e.deal_id = d.id and e.to_status = 'done'"
            " where d.status = 'done' and u.email like $1 order by d.id, e.id",
            demo_vendors.MINE,
        )

    events = history_events()
    assert len(events) == made["jobs"] > 0
    assert len({e["id"] for e in events}) == len(events)
    for e in events:
        assert e["event_id"] is not None
        assert (e["from_status"], e["to_status"], e["code"]) == ("checking", "done", "checked")
        assert e["at"] == e["done_posted_at"] and e["by_id"] == e["owner_id"]

    for vendor in spec["vendors"]:
        if vendor["state"] != "approved":
            continue
        email = demo_vendors.vendor_mail(vendor["no"])
        expected = {str(e["id"]) for e in events if e["email"] == email}
        api.cookies.clear()
        assert (
            api.post("/auth/login", json={"email": email, "password": password}).status_code == 200
        )
        summary = api.get("/vendor/visits/summary")
        assert summary.status_code == 200, summary.text
        seen, before = [], None
        for _ in range(len(expected) + 1):
            params = {"tab": "done", "limit": 2} | ({"before": before} if before else {})
            response = api.get("/vendor/visits", params=params)
            assert response.status_code == 200, response.text
            page = response.json()
            seen.extend(row["deal_id"] for row in page["items"])
            before = page["next_before"]
            if before is None:
                break
        assert before is None
        assert len(seen) == summary.json()["done"] == len(expected)
        assert set(seen) == expected

    # 같은 시연 데이터를 다시 넣어도 완료 이력은 중복되지 않아요.
    assert asyncio.run(demo_vendors.build(password, spec=spec))["jobs"] == 0
    assert history_events() == events
    asyncio.run(demo_vendors.undo())
    assert history_events() == []
    assert query("select count(*) n from deal_events")[0]["n"] == len(normal_events)
    assert (
        query("select * from deal_events where deal_id = $1 order by id", uuid.UUID(did))
        == normal_events
    )

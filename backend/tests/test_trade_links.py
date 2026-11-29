"""공정별 링크(#249 리뷰): 도배 · 목공 공사에서 목공 알림 · 대화 링크가 목공 탭 · 창으로 가는지."""

import re
import uuid
from datetime import timedelta

from app.calc import deadline
from app.notify import catalog
from app.shared.clock import today_seoul
from tests.conftest import query
from tests.helpers import use
from tests.test_final_plan import MOK, accept, proposal_of, two
from tests.test_overview import finished_and_reselected
from tests.test_v3_jobs_sweep import changed, deal_of, handle
from tests.test_v3_thread_api import open_thread
from tests.test_visit_inbox import login


def test_customer_links_always_carry_trade():
    """고객이 받는 공사 화면 링크는 모두 ?trade={trade}가 있어요(새 kind도 빠뜨리지 않게)"""
    for kind, k in catalog.KINDS.items():
        if k.who in ("customer", "any") and k.link.startswith("/projects/{pid}"):
            assert k.link.endswith("?trade={trade}"), kind
            assert "?trade=mokgong" in catalog.link(kind, pid="p", vid="v", trade="mokgong")


def links(owner: uuid.UUID, kind: str) -> list[str]:
    rows = query(
        "select link from notifications where user_id = $1 and kind = $2 order by created_at",
        owner,
        kind,
    )
    return [r["link"] for r in rows]


def test_mokgong_notices_and_thread_open_mokgong_in_two_trade_home(api):
    customer, pid, dm, dd = two(api)
    owner = query("select owner_id from projects where id = $1", uuid.UUID(pid))[0]["owner_id"]
    m, d = deal_of(dm), deal_of(dd)

    # 공사 날짜 기한: 목공은 목공, 도배는 도배 일정 창
    assert changed(handle("deal_dates_due", m["id"], m["dates_due_at"]))
    assert changed(handle("deal_dates_due", d["id"], d["dates_due_at"]))
    assert sorted(links(owner, "dates_due")) == sorted(
        [f"/projects/{pid}/schedule?trade=mokgong", f"/projects/{pid}/schedule?trade=dobae"]
    )

    # 목공 날짜 → 수락 → 공사 끝 알림 · 자동 완료 · 리뷰 답글
    xid = proposal_of(api, "barum@mitjip.test", dm, MOK)
    assert links(owner, "dates_proposed") == [f"/projects/{pid}/schedule?trade=mokgong"]
    use(api, customer)
    assert accept(api, pid, dm, xid, 0).status_code == 200
    today = today_seoul()
    query(
        "update deals set start_date = $1, end_date = $2 where id = $3",
        today - timedelta(days=3),
        today,
        m["id"],
    )
    login(api, "barum@mitjip.test")
    r = api.post(f"/vendor/jobs/{dm}/done", json={"note": "몰딩 끝"})
    assert r.status_code == 200, r.text
    assert links(owner, "work_done") == [f"/projects/{pid}/plan?trade=mokgong"]
    posted = deal_of(dm)["done_posted_at"]
    assert changed(handle("deal_done_remind", m["id"], deadline.done_remind_at(posted)))
    assert links(owner, "done_remind") == [f"/projects/{pid}/schedule?trade=mokgong"]
    assert changed(handle("deal_auto_done", m["id"], deadline.auto_done_at(posted)))
    assert links(owner, "auto_done") == [f"/projects/{pid}/review?trade=mokgong"]

    use(api, customer)
    r = api.post(f"/projects/{pid}/deals/{dm}/review", json={"rating": 5, "tags": ["tidy"]})
    assert r.status_code == 201, r.text
    login(api, "barum@mitjip.test")
    (rid,) = [str(x["id"]) for x in query("select id from reviews")]
    assert api.put(f"/vendor/reviews/{rid}/reply", json={"body": "감사해요"}).status_code == 201
    assert links(owner, "review_replied") == [f"/projects/{pid}/review?trade=mokgong"]

    # 목공 업체 대화 머리의 견적서 · 공사 링크도 목공 탭으로
    use(api, customer)
    (v,) = query(
        "select id, vendor_id from visits where project_id = $1 and trade = 'mokgong'",
        uuid.UUID(pid),
    )
    tid = open_thread(uuid.UUID(pid), v["vendor_id"], owner, v["id"], vendor_label="바름집수리")
    head = api.get(f"/threads/{tid}").json()
    assert head["links"] == {
        "quote": f"/projects/{pid}/quotes?trade=mokgong",
        "project": f"/projects/{pid}?trade=mokgong",
    }

    # 고객이 받은 공사 화면 알림 링크는 모두 공정을 달고 있어요
    rows = query("select link from notifications where user_id = $1", owner)
    assert rows
    for row in rows:
        if row["link"].startswith("/projects/"):
            assert re.search(r"[?&]trade=(dobae|mokgong)$", row["link"]), row["link"]


def test_todo_links_carry_trade(api):
    """공사 할 일 링크도 그 공정 탭으로(끝남 · 공정표 링크에 공정이 빠지던 것)"""
    _customer, pid, _dm, _dd = finished_and_reselected(api)
    mok, dob = api.get(f"/projects/{pid}/overview").json()["trades"]
    assert mok["todo"]["link"] == f"/projects/{pid}?trade=mokgong"
    assert dob["todo"]["link"] == f"/projects/{pid}/vendors?trade=dobae"  # 이미 있으면 그대로

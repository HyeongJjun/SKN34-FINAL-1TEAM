"""공정별 링크(#249 리뷰): 도배 · 목공 공사에서 목공 알림 · 대화 링크가 목공 탭 · 창으로 가는지."""

import re
import uuid
from datetime import timedelta

from app.calc import deadline
from app.notify import catalog
from app.shared.clock import today_seoul
from tests.conftest import query
from tests.helpers import signup, use
from tests.test_deal import confirm
from tests.test_final_plan import BOTH, MOK, accept, proposal_of, two
from tests.test_overview import finished_and_reselected
from tests.test_project import body as project_body
from tests.test_quote_compare import quote
from tests.test_v3_jobs_sweep import changed, deal_of, handle
from tests.test_v3_thread_api import open_thread
from tests.test_v3_thread_api import send as post_msg
from tests.test_visit_inbox import login
from tests.test_visit_request import SHARE, listed, send
from tests.test_visit_vendors import NOWON_32


def test_customer_links_always_carry_trade():
    """고객이 받는 공사 화면 링크는 모두 trade={trade}가 있어요(새 kind도 빠뜨리지 않게)"""
    for kind, k in catalog.KINDS.items():
        if k.who in ("customer", "any") and k.link.startswith("/projects/{pid}"):
            assert re.search(r"[?&]trade=\{trade\}$", k.link), kind
            assert catalog.link(kind, pid="p", vid="v", trade="mokgong").endswith("trade=mokgong")


# 처리할 일이 있는 알림 → 그 일을 하는 일정 창 화면(공정표 창 /plan에는 처리 단추가 없어요, #249 리뷰)
ACTION_VIEW = {
    "dates_proposed": "dates",
    "dates_due": "dates",
    "request_due": "dates",
    "extra_added": "extra",
    "work_done": "done",
    "done_remind": "done",
}


def test_action_notices_open_the_window_that_handles_them():
    for kind, view in ACTION_VIEW.items():
        got = catalog.link(kind, pid="p", trade="mokgong")
        assert got == f"/projects/p/schedule?view={view}&trade=mokgong", kind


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
        [
            f"/projects/{pid}/schedule?view=dates&trade=mokgong",
            f"/projects/{pid}/schedule?view=dates&trade=dobae",
        ]
    )

    # 목공 날짜 → 수락 → 공사 끝 알림 · 자동 완료 · 리뷰 답글
    xid = proposal_of(api, "barum@mitjip.test", dm, MOK)
    assert links(owner, "dates_proposed") == [f"/projects/{pid}/schedule?view=dates&trade=mokgong"]
    use(api, customer)
    (mt,) = [
        t for t in api.get(f"/projects/{pid}/overview").json()["trades"] if t["trade"] == "mokgong"
    ]
    assert mt["todo"]["link"] == f"/projects/{pid}/schedule?view=dates&trade=mokgong"  # 할 일도
    assert accept(api, pid, dm, xid, 0).status_code == 200
    today = today_seoul()
    query(
        "update deals set start_date = $1, end_date = $2 where id = $3",
        today - timedelta(days=3),
        today,
        m["id"],
    )
    login(api, "barum@mitjip.test")
    r = api.post(
        f"/vendor/jobs/{dm}/extras",
        json={
            "title": "문틀 보강",
            "reason": "문틀이 벌어져 보강했어요.",
            "entered_amount": 50_000,
            "vat_mode": "excluded",
        },
    )
    assert r.status_code == 201, r.text
    assert links(owner, "extra_added") == [f"/projects/{pid}/schedule?view=extra&trade=mokgong"]
    r = api.post(f"/vendor/jobs/{dm}/done", json={"note": "몰딩 끝"})
    assert r.status_code == 200, r.text
    assert links(owner, "work_done") == [f"/projects/{pid}/schedule?view=done&trade=mokgong"]
    use(api, customer)
    (mt,) = [
        t for t in api.get(f"/projects/{pid}/overview").json()["trades"] if t["trade"] == "mokgong"
    ]
    assert mt["todo"]["link"] == f"/projects/{pid}/schedule?view=done&trade=mokgong"
    posted = deal_of(dm)["done_posted_at"]
    assert changed(handle("deal_done_remind", m["id"], deadline.done_remind_at(posted)))
    assert links(owner, "done_remind") == [f"/projects/{pid}/schedule?view=done&trade=mokgong"]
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


def both_trades_vendor(api):
    """솜씨공방(도배 · 목공 둘 다)과 마루와벽(도배)에 실측을 요청한 도배 · 목공 집"""
    a = listed(api, "somssi@mitjip.test", "솜씨공방", trades=["dobae", "mokgong"])
    b = listed(api, "maru@mitjip.test", "마루와벽")
    customer = signup(api, "home@mitjip.test")
    pid = api.post("/projects", json=project_body(**{**NOWON_32, "trades": BOTH})).json()["id"]
    assert send(api, pid, [a, b], share_contact_ids=[a, b], **SHARE).status_code == 201
    assert send(api, pid, [a], trade="mokgong").status_code == 201
    vis = {
        (r["trade"], str(r["vendor_id"])): str(r["id"])
        for r in query("select id, trade, vendor_id from visits")
    }
    # 실측이 잡히면 열리는 (공사, 업체) 대화 하나를 두 공정이 같이 써요
    owner = query("select owner_id from projects where id = $1", uuid.UUID(pid))[0]["owner_id"]
    tid = open_thread(
        uuid.UUID(pid), uuid.UUID(a), owner, uuid.UUID(vis[("mokgong", a)]), vendor_label="솜씨공방"
    )
    return customer, pid, a, b, vis, tid


def thread_status(tid) -> str:
    return query("select status from threads where id = $1", tid)[0]["status"]


def test_one_trade_ending_keeps_chat_open_while_other_trade_goes_on(api):
    """같은 업체가 도배 · 목공을 다 할 때: 도배 요청이 끝나도 목공이 살아 있으면 대화를 닫지 않아요"""
    customer, _pid, a, _b, vis, tid = both_trades_vendor(api)
    login(api, "somssi@mitjip.test")
    r = api.post(f"/vendor/visits/{vis[('dobae', a)]}/decline", json={"code": "full"})
    assert r.status_code == 200, r.text
    assert thread_status(tid) == "open"
    use(api, customer)
    assert post_msg(api, tid, "목공은 언제 오세요?").status_code == 201
    # 목공까지 끝나면 그때 닫아요(전과 같음)
    login(api, "somssi@mitjip.test")
    r = api.post(f"/vendor/visits/{vis[('mokgong', a)]}/decline", json={"code": "full"})
    assert r.status_code == 200, r.text
    assert thread_status(tid) == "read_only"


def test_other_vendor_chosen_for_dobae_keeps_mokgong_chat_open(api):
    customer, pid, a, b, vis, tid = both_trades_vendor(api)
    login(api, "maru@mitjip.test")
    quote(api, vis[("dobae", b)], 3_080_000)
    use(api, customer)
    r = confirm(api, pid, vis[("dobae", b)])
    assert r.status_code == 200, r.text
    assert vis[("dobae", a)] in r.json()["closed"]  # 솜씨공방 도배 요청은 닫히고
    assert thread_status(tid) == "open"  # 목공 요청이 살아 있어 대화는 그대로
    assert post_msg(api, tid, "목공 실측 날짜 알려 주세요").status_code == 201

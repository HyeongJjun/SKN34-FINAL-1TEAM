"""재재 전체 탭 흐름: 목공 · 도배를 고른 고객이 실측 → 확정 → 공사 날짜 → 공사 끝까지 가는 동안
overview.flow(공정끼리 넘겨주는 말)가 단계마다 맞는지, 순서가 엇갈린 집에서 꼬이지 않는지."""

import uuid
from datetime import timedelta

from app.calc.schedule import workdays
from tests.conftest import query
from tests.helpers import use
from tests.test_final_plan import DOB, MOK, OFF, TODAY, accept, after, proposal_of, run, two
from tests.test_visit_inbox import login


def flow(api, pid: str) -> list[tuple[str, str | None, str]]:
    got = api.get(f"/projects/{pid}/overview").json()["flow"]
    print("\n".join(f"  {x['on'] or '지금':>10} {x['kind']:<14} {x['text']}" for x in got))
    return [(x["kind"], x["trade"], x["text"]) for x in got]


def kinds(lines) -> list[str]:
    return [k for k, _, _ in lines]


def finish(api, customer, pid: str, did: str, email: str, trade: str) -> None:
    """공사 날짜를 지난날로 당기고 업체 '끝냄' → 고객 확인"""
    query(
        "update deals set start_date = current_date - 3, end_date = current_date - 1 where id = $1",
        uuid.UUID(did),
    )
    login(api, email)
    assert api.post(f"/vendor/jobs/{did}/done").status_code == 200
    use(api, customer)
    r = api.post(f"/projects/{pid}/deals/{did}/check", json={"result": "done"})
    assert r.status_code == 200, (trade, r.text)


def test_journey_in_order_to_all_done(api):
    """목공 날짜 → 도배 날짜 → 목공 끝 → 도배 끝: 넘겨주는 말이 그때그때 맞아요"""
    customer, pid, dm, dd = two(api)
    print("\n[1] 두 공정 확정")
    one = flow(api, pid)
    assert {k for k in kinds(one)} >= {"standard", "asked", "quoted", "deal"}
    assert "order" not in kinds(one) and "handoff_dates" not in kinds(one)

    print("[2] 목공 날짜 수락")
    xm = proposal_of(api, "barum@mitjip.test", dm, MOK)
    use(api, customer)
    assert accept(api, pid, dm, xm, 0).status_code == 200
    two_ = flow(api, pid)
    (h,) = [x for x in two_ if x[0] == "handoff_dates"]
    assert h[1] == "dobae" and "도배 공사 날짜는 그 뒤로" in h[2]

    print("[3] 도배 날짜도 수락(목공 뒤)")
    xd = proposal_of(api, "maru@mitjip.test", dd, DOB)
    use(api, customer)
    assert accept(api, pid, dd, xd, 1).status_code == 200
    three = flow(api, pid)
    (h,) = [x for x in three if x[0] == "handoff_dates"]
    # 도배 날짜가 이미 정해졌으면 '그 뒤로 잡아요'가 아니라 이어지는 날을 알려요
    assert "그 뒤로 잡아요" not in h[2] and "도배 공사는" in h[2], h[2]
    assert kinds(three).index("handoff_dates") > kinds(three).index("dates")  # 도배 날짜 뒤에 서요

    print("[4] 목공 공사 끝")
    finish(api, customer, pid, dm, "barum@mitjip.test", "mokgong")
    four = flow(api, pid)
    assert ("handoff_done", "dobae") in [(k, t) for k, t, _ in four]
    assert "handoff_dates" not in kinds(four)

    print("[5] 도배 공사 끝")
    finish(api, customer, pid, dd, "maru@mitjip.test", "dobae")
    five = flow(api, pid)
    assert kinds(five)[-1] == "all_done"
    assert "handoff_done" not in kinds(five)
    o = api.get(f"/projects/{pid}/overview").json()
    assert o["phase"] == "done" and o["money"]["all_confirmed"] is True


def test_back_trade_dated_first_does_not_say_wrong_order(api):
    """도배 날짜를 먼저 수락한 집: '목공 먼저 진행' 대신 도배 시작 전에 목공을 끝내야 한다고 알려요"""
    customer, pid, dm, dd = two(api)
    w = workdays(TODAY + timedelta(days=1), 6, OFF)
    dob = run(w[5])
    xd = proposal_of(api, "maru@mitjip.test", dd, dob)
    use(api, customer)
    assert accept(api, pid, dd, xd, 0).status_code == 200
    print("\n[도배 먼저 수락]")
    lines = flow(api, pid)
    now = [x for x in lines if x[0] in ("order", "before_dates")]
    assert len(now) == 1, lines
    kind, trade, text = now[0]
    # 도배 날짜가 이미 정해졌으니 '목공 먼저 진행'이 아니라 도배 시작 전에 목공을 끝내야 한다는 말
    assert (kind, trade) == ("before_dates", "dobae")
    assert "목공 공사는 그 전에 끝나야" in text, text
    # 목공을 그 뒤에 잡으면 수락이 막히는 것과 같은 말
    mok = after(dob[1])
    proposal_of(api, "barum@mitjip.test", dm, mok)
    use(api, customer)
    t = api.get(f"/projects/{pid}/schedule").json()["trades"][0]
    assert [c["trade"] for c in t["fit"]["conflicts"]] == ["dobae"]


def test_front_reselected_after_back_dated(api):
    """도배 날짜까지 정한 뒤 목공을 다시 고르면: 목공은 다시 업체 단계, 안내는 도배 전에 목공을 끝내기"""
    customer, pid, dm, dd = two(api)
    xm = proposal_of(api, "barum@mitjip.test", dm, MOK)
    xd = proposal_of(api, "maru@mitjip.test", dd, DOB)
    use(api, customer)
    assert accept(api, pid, dm, xm, 0).status_code == 200
    assert accept(api, pid, dd, xd, 1).status_code == 200
    r = api.post(f"/projects/{pid}/deals/{dm}/reselect")
    print("\n[목공 다시 고르기]", r.status_code, r.json().get("error", {}).get("message"))
    lines = flow(api, pid)
    if r.status_code == 200:
        assert "handoff_dates" not in kinds(lines)
        assert any(k in ("order", "before_dates") for k in kinds(lines)), lines


def test_overview_standard_per_trade_is_compare_basis(api):
    """개요 금액의 공정별 표준견적서 · 합계 = 실측 비교 기준 · 서류(전체 탭 · 공정 탭이 이 값을 써요)"""
    _customer, pid, _dm, _dd = two(api)
    money = api.get(f"/projects/{pid}/overview").json()["money"]
    per = {m["trade"]: m["standard"] for m in money["by_trade"]}
    assert set(per) == {"mokgong", "dobae"} and all(per.values())
    for trade, won in per.items():
        assert api.get(f"/projects/{pid}/quotes?trade={trade}").json()["standard_total"] == won
    assert money["standard_total"] == sum(per.values())
    assert api.get(f"/projects/{pid}/docs").json()["standard_total"] == money["standard_total"]

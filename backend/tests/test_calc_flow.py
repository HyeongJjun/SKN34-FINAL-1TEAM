"""전체 흐름(재재 '전체' 탭) 판정 (계산 엔진, 오늘 인자)."""

from datetime import UTC, date, datetime

from app.calc.progress import TradeFacts, flow, progress

TODAY = date(2026, 12, 20)
NOW = datetime(2026, 12, 20, 3, 0, tzinfo=UTC)


def facts(trade: str, **over) -> TradeFacts:
    base = {
        "trade": trade,
        "created_on": date(2026, 12, 1),
        "standard_on": date(2026, 12, 1),
        "asked": 0,
        "asked_on": None,
        "quotes": 0,
        "waiting": 0,
        "quoted_on": None,
    }
    return TradeFacts(**{**base, **over})


def asked(trade: str, **over) -> TradeFacts:
    return facts(trade, asked=2, asked_on=date(2026, 12, 2), waiting=2, **over)


def dealt(trade: str, status: str, **over) -> TradeFacts:
    base = {
        "asked": 2,
        "asked_on": date(2026, 12, 2),
        "quotes": 2,
        "quoted_on": date(2026, 12, 4),
        "deal_status": status,
        "deal_on": date(2026, 12, 5),
    }
    return facts(trade, **{**base, **over})


def run(*fs: TradeFacts, today: date = TODAY):
    return flow([(f, progress(f, today, NOW)) for f in fs], today)


def kinds(evs) -> list[tuple]:
    return [(e.kind, e.trade) for e in evs]


def test_just_standard_once_for_two_trades():
    assert kinds(run(facts("mokgong"), facts("dobae"))) == [("standard", None)]


def test_back_trade_ahead_says_order():
    out = run(facts("mokgong"), asked("dobae"))
    assert kinds(out) == [("standard", None), ("asked", "dobae"), ("order", "dobae")]
    assert out[-1].prev == "mokgong" and out[-1].on is None


def test_front_waiting_quotes_suggests_back_vendors():
    out = run(asked("mokgong"), facts("dobae"))
    assert kinds(out)[-1] == ("together", "dobae")
    assert out[1].count == 2


def test_front_dates_hand_off_end_day():
    mok = dealt(
        "mokgong",
        "scheduled",
        accepted_on=date(2026, 12, 6),
        start=date(2026, 12, 8),
        end=date(2026, 12, 10),
    )
    out = run(mok, asked("dobae"), today=date(2026, 12, 7))
    h = next(e for e in out if e.kind == "handoff_dates")
    assert (h.trade, h.prev, h.on, h.day) == (
        "dobae",
        "mokgong",
        date(2026, 12, 6),
        date(2026, 12, 10),
    )
    assert "started" not in [e.kind for e in out]  # 시작 전
    assert "order" not in [e.kind for e in out]  # 앞 공정 날짜가 정해지면 순서 말은 없다
    started = run(mok, asked("dobae"), today=date(2026, 12, 8))
    assert ("started", "mokgong") in kinds(started)


def test_front_done_then_back_turn_then_all_done():
    mok = dealt(
        "mokgong",
        "done",
        accepted_on=date(2026, 12, 6),
        start=date(2026, 12, 8),
        end=date(2026, 12, 10),
        work_done_on=date(2026, 12, 10),
    )
    out = run(mok, asked("dobae"))
    tail = [e for e in out if e.on == date(2026, 12, 10)]
    assert kinds(tail) == [("done", "mokgong"), ("handoff_done", "dobae")]
    assert "handoff_dates" not in [e.kind for e in out]  # 끝났으면 끝나는 날 말은 빼요
    dob = dealt(
        "dobae",
        "done",
        accepted_on=date(2026, 12, 11),
        start=date(2026, 12, 14),
        end=date(2026, 12, 15),
        work_done_on=date(2026, 12, 15),
    )
    out = run(mok, dob)
    assert "handoff_done" not in [e.kind for e in out]  # 뒤 공정도 끝났으면 '차례' 말은 없다
    assert out[-1].kind == "all_done" and out[-1].on == date(2026, 12, 15)


def test_work_done_waits_check():
    dob = dealt("dobae", "checking", accepted_on=date(2026, 12, 6), start=date(2026, 12, 8),
                end=date(2026, 12, 9), work_done_on=date(2026, 12, 9))  # fmt: skip
    out = run(dob)
    assert kinds(out)[-1] == ("work_done", "dobae")
    assert "all_done" not in [e.kind for e in out]


def test_past_is_by_date():
    mok = dealt("mokgong", "confirmed", asked_on=date(2026, 12, 3), quoted_on=date(2026, 12, 6),
                deal_on=date(2026, 12, 7))  # fmt: skip
    dob = asked("dobae", quotes=1, quoted_on=date(2026, 12, 4))
    days = [e.on for e in run(mok, dob) if e.on]
    assert days == sorted(days)
    assert kinds(run(mok, dob))[1:3] == [("asked", "dobae"), ("asked", "mokgong")]


def test_one_trade_never_goes_backwards():
    """날짜가 거꾸로 적혀도(시작일이 확정보다 앞) 한 공정 안 순서는 요청 → … → 시작"""
    mok = dealt("mokgong", "scheduled", accepted_on=date(2026, 12, 6), start=date(2026, 12, 3),
                end=date(2026, 12, 9))  # fmt: skip
    out = run(mok, facts("dobae"))
    mine = [e.kind for e in out if e.trade == "mokgong"]
    assert mine == ["asked", "quoted", "deal", "dates", "started"]
    assert next(e for e in out if e.kind == "started").on == date(2026, 12, 3)  # 보이는 날은 그대로
    assert out[0].kind == "standard"


def test_three_trades_hand_off_in_order():
    """공정이 셋(목공 → 도배 → 장판)이어도 붙어 있는 두 공정끼리만 넘겨줘요"""
    mok = dealt("mokgong", "done", accepted_on=date(2026, 12, 6), start=date(2026, 12, 8),
                end=date(2026, 12, 9), work_done_on=date(2026, 12, 9))  # fmt: skip
    dob = dealt("dobae", "scheduled", accepted_on=date(2026, 12, 10), start=date(2026, 12, 14),
                end=date(2026, 12, 15))  # fmt: skip
    out = run(mok, dob, facts("jangpan"), today=date(2026, 12, 11))
    hand = [(e.kind, e.prev, e.trade) for e in out if e.kind.startswith("handoff")]
    assert hand == [("handoff_done", "mokgong", "dobae"), ("handoff_dates", "dobae", "jangpan")]
    assert next(e for e in out if e.kind == "handoff_dates").day == date(2026, 12, 15)


def test_both_dated_says_next_start_not_later():
    """두 공정 날짜를 다 정하면 '그 뒤로 잡아요' 대신 뒤 공정 시작일, 뒤 공정 수락 뒤에 세워요"""
    mok = dealt("mokgong", "scheduled", accepted_on=date(2026, 12, 6), start=date(2026, 12, 8),
                end=date(2026, 12, 10))  # fmt: skip
    dob = dealt("dobae", "scheduled", accepted_on=date(2026, 12, 7), start=date(2026, 12, 11),
                end=date(2026, 12, 14))  # fmt: skip
    out = run(mok, dob, today=date(2026, 12, 7))
    h = next(e for e in out if e.kind == "handoff_dates")
    assert (h.day, h.next_day, h.on) == (date(2026, 12, 10), date(2026, 12, 11), date(2026, 12, 7))
    assert [e.kind for e in out].index("handoff_dates") > [(e.kind, e.trade) for e in out].index(
        ("dates", "dobae")
    )


def test_back_dated_first_asks_front_to_finish_before():
    """뒤 공정 날짜만 먼저 정했으면 '순서' 말 대신 그 시작 전에 앞 공정을 끝내라는 말"""
    dob = dealt("dobae", "scheduled", accepted_on=date(2026, 12, 6), start=date(2026, 12, 15),
                end=date(2026, 12, 16))  # fmt: skip
    out = run(dealt("mokgong", "confirmed"), dob)
    now = [e for e in out if e.on is None]
    assert [(e.kind, e.prev, e.trade, e.day) for e in now] == [
        ("before_dates", "mokgong", "dobae", date(2026, 12, 15))
    ]

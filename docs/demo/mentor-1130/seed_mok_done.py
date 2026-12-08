"""dev 스택용(커밋 안 함): 목공 업체 '나무결목공' + 목공 · 도배 둘 다 끝까지(리뷰 · 답글) 간 공사 2개.
app.demo(v3 시연 데이터)가 먼저 들어가 있어야 한다(마루와벽 · 관리자). 다시 돌리면 있는 계정은 건너뛴다."""

import asyncio
import uuid
from datetime import date, time, timedelta

from sqlalchemy import event
from sqlalchemy.orm import Session

from app import demo as D
from app.auth import repository as auth_repo
from app.calc.schedule import WEEKEND, is_off, workdays
from app.db import SessionLocal, engine
from app.files import service as files_service
from app.notify import service as notify_service
from app.project import service as project_service
from app.project.schemas import HomeInfoIn
from app.quote.schemas import QuoteDraftIn
from app.refprice.holidays import days_off
from app.review import service as review_service
from app.review.schemas import ReplyIn, ReviewWriteIn
from app.schedule import service as schedule_service
from app.schedule.schemas import AcceptIn, CheckIn, ConfirmIn, DatesIn, DoneIn
from app.seed import LICENSE
from app.shared.clock import now_utc
from app.visit import flow as visit_flow
from app.visit import service as visit_service
from app.vendor import service as vendor_service
from app.vendor.schemas import (
    AreaIn,
    FaqIn,
    PortfolioIn,
    PriceFileIn,
    PriceLineIn,
    PriceSetIn,
    ProfileIn,
    ReviewIn,
    VendorSignupIn,
)
from app.visit.schemas import ShortlistIn, SlotIn, VisitCreateIn, VisitedIn, WindowIn

NAMU = "v3-namu@mitjip.test"
MOK_PRICES = {
    "frame": 18000, "board": 12000, "ceiling_mat": 9000, "door": 90000, "casing": 4500,
    "door_mat": 180000, "molding": 7800, "molding_mat": 3000, "base": 3600, "base_mat": 2000,
}  # fmt: skip
CUSTS = (("c12", "송마감", 75), ("c13", "유완료", 55))  # (이메일 앞, 이름, 요청한 날 = 오늘 - n일)
MOK_REVIEW = ("몰딩 이음이 깔끔해요. 도배 날짜에 맞춰 하루 일찍 끝내 주셨어요.", ["seam", "tidy"])
MOK_REPLY = "고맙습니다. 몰딩이 벌어지면 1년 안에 다시 와서 고쳐 드려요."


async def _namu(s, admin, password, today):
    user = await auth_repo.user_by_email(s, NAMU)
    if user is not None:
        return user
    data = VendorSignupIn(
        biz_name="나무결목공", owner_name="정나무", phone="01000003007", trades=["mokgong"],
        areas=[AreaIn(sido="seoul", sgg=g) for g in ("노원구", "도봉구")], name="정나무",
        email=NAMU, password=password, biz_no="9990003007",
    )  # fmt: skip
    lic = D._upload("시연용-사업자등록증.pdf", LICENSE, "application/pdf")
    user, _ = await vendor_service.signup(s, data, lic, "192.0.2.40")
    await vendor_service.review(s, admin, user.id, ReviewIn(action="approve"), today)
    prof = await vendor_service.get_profile(s, user)
    await vendor_service.save_profile(
        s, user,
        ProfileIn(
            updated_at=prof.updated_at, phone="01000003007", address="서울 노원구 (시연용 주소)",
            trades=["mokgong"], areas=[AreaIn(sido="seoul", sgg=g) for g in ("노원구", "도봉구")],
            contact_method="phone", call_start=time(9), call_end=time(18), visit_fee=0,
            tax_kind="general", instant_default=True, visit_capacity=2,
            intro="노원 · 도봉에서 몰딩 · 걸레받이 · 문틀을 10년 했어요. 도배 전에 끝내 드려요.",
            faqs=[FaqIn(key=k, answer=a) for k, a in D.FAQS["mokgong"].items()],
        ),
        today,
    )  # fmt: skip
    for i, (title, space, py) in enumerate((("상계동 32평 몰딩", "거실", 32), ("중계동 24평 걸레받이", "안방", 24))):
        fid = await D._put(s, user, "portfolio", D._jpeg(40 + i), "image/jpeg", f"사례-{i + 1}.jpg")
        await vendor_service.add_portfolio(
            s, user,
            PortfolioIn(title=title, space=space, pyeong=py, paper="basic",
                        taken_on=today - timedelta(days=50 * (i + 1)), file_id=fid),
            today,
        )  # fmt: skip
    doc = files_service.Prepared(kind="price_doc", data=D.PRICE_PDF, content_type="application/pdf", filename="단가표.pdf")
    row = await files_service.persist(s, user.id, doc)
    await s.commit()
    await vendor_service.add_price_file(s, user, PriceFileIn(file_id=row.id, trade="mokgong"))
    lines = [PriceLineIn(key=k, unit_price=v) for k, v in MOK_PRICES.items()]
    await vendor_service.save_prices(s, user, "mokgong", PriceSetIn(lines=lines))
    await vendor_service.confirm_prices(s, user, "mokgong")
    await s.commit()
    return user


def _wd(day: date, off) -> date:
    while is_off(day, off, WEEKEND):
        day += timedelta(days=1)
    return day


async def _one(s, cust, R: date, vendors: dict, off, today) -> dict:
    """요청 → 기간 답(바로 확정) → 반나절 → 실측 끝 → 견적서 → 확정 → 날짜 → 수락 → 끝 → 확인 → 리뷰 → 답글"""
    kst = D._kst
    with D._at(kst(R - timedelta(days=1), 20)):
        data = HomeInfoIn(
            sido="seoul", sgg="노원구", emd="상계동", area_m2=D.V3_HOUSE["area"], area_basis="supply",
            occupied=False, grade="basic", start_date=R + timedelta(days=D.V3_GAP), mokgong=["molding", "base"],
        )  # fmt: skip
        pid = (await project_service.create(s, cust, data, R - timedelta(days=1))).id
        for trade, v in vendors.items():
            await visit_flow.add_shortlist(s, cust, pid, ShortlistIn(trade=trade, vendor_id=v.id))
    visits, deals = {}, {}
    for trade, v in vendors.items():
        at = kst(R, 21, 40 if trade == "mokgong" else 45)
        with D._at(at):
            out = await visit_flow.request(
                s, cust, pid,
                VisitCreateIn(trade=trade, vendor_ids=[v.id], wish_start=R + timedelta(days=20), wish_end=R + timedelta(days=34)),
                at,
            )  # fmt: skip
        if out.failed:
            raise RuntimeError(f"{trade} 실측 요청 실패")
        visits[trade] = out.created[0].id
    slot_day = {"mokgong": _wd(R + timedelta(days=24), off), "dobae": _wd(R + timedelta(days=27), off)}
    for trade, v in vendors.items():
        at = kst(R + timedelta(days=1), 8, 30)
        with D._at(at):
            await visit_flow.answer_window(
                s, v, visits[trade],
                WindowIn(start=slot_day[trade], end=slot_day[trade] + timedelta(days=5), instant=True), at,
            )  # fmt: skip
        at = kst(R + timedelta(days=1), 12)
        with D._at(at):
            await visit_flow.pick(s, cust, pid, visits[trade], SlotIn(day=slot_day[trade], half="am"), at)
        at = kst(slot_day[trade], 13, 30)
        with D._at(at):
            await visit_flow.visited(s, cust, pid, visits[trade], VisitedIn(result="visited"), at)
        qday = slot_day[trade] + timedelta(days=1)
        mok = trade == "mokgong"
        with D._at(kst(qday, 10)):
            name = "나무결목공_견적서.pdf" if mok else "마루와벽_상계동_견적서.pdf"
            fid = await D._put(s, v, "quote_doc", D.V3_QUOTE_PDF, "application/pdf", name)
            q = QuoteDraftIn(
                file_ids=[fid], measured_on=slot_day[trade], entered_amount=920_000 if mok else 3_267_000,
                vat_mode="included", days=2, valid_until=R + timedelta(days=44),
                incl_removal=True, incl_waste=True, paper_spec=None if mok else "LX 베스띠", warranty_months=12,
            )  # fmt: skip
            await visit_service.save_quote(s, v, visits[trade], q, qday)
            await visit_service.send_quote(s, v, visits[trade], qday)
    # 확정 · 공사 날짜: 목공 2일 → 다음 일하는 날부터 도배 2일
    cday = R + timedelta(days=30)
    mok_days = workdays(R + timedelta(days=D.V3_GAP), 2, off)
    dobae_days = workdays(mok_days[-1] + timedelta(days=1), 2, off)
    days = {"mokgong": mok_days, "dobae": dobae_days}
    seen = 0
    for trade, v in vendors.items():
        with D._at(kst(cday, 14)):
            out = await schedule_service.confirm(s, cust, pid, visits[trade], ConfirmIn(seen_ver=1), cday)
        deals[trade] = out.deal.id
        with D._at(kst(cday, 16)):
            job = await schedule_service.propose_dates(s, v, deals[trade], DatesIn(days=days[trade], crew=2, method="app"), cday)
        aday = cday + timedelta(days=1)
        with D._at(kst(aday, 9)):
            acc = await schedule_service.accept_dates(
                s, cust, pid, deals[trade], job.proposal.id, AcceptIn(seen_version=seen), aday
            )
        seen = acc.final_version
    for trade, v in vendors.items():
        last = days[trade][-1]
        with D._at(kst(last, 18)):
            shots = [await D._put(s, v, "done_photo", D._jpeg(50 + i), "image/jpeg", f"끝-{i + 1}.jpg") for i in range(2)]
            note = "몰딩 · 걸레받이 다 붙였어요. 도배 전에 실리콘 마른 것 확인했어요." if trade == "mokgong" else "방 3곳 · 거실 다 끝냈어요. 남은 벽지 1롤은 베란다에 뒀어요."
            await schedule_service.finish(s, v, deals[trade], last, DoneIn(done_on=last, note=note, photo_file_ids=shots))
        check = last + timedelta(days=1)
        with D._at(kst(check, 10)):
            await schedule_service.check_work(s, cust, pid, deals[trade], CheckIn(result="done"), check)
        body, tags = MOK_REVIEW if trade == "mokgong" else D.V3_REVIEWS[5]
        with D._at(kst(check, 10, 5)):
            rv = await review_service.write(s, cust, pid, deals[trade], ReviewWriteIn(rating=5, tags=tags, body=body))
        with D._at(kst(check + timedelta(days=1), 9)):
            await review_service.reply(s, v, rv.id, ReplyIn(body=MOK_REPLY if trade == "mokgong" else D.V3_REPLY))
    return {"pid": pid, "deals": deals}


async def main():
    from app import worker

    password = D.demo_password()
    now = now_utc()
    today = D.svc_today(now)
    off = days_off(today - timedelta(days=400), today + timedelta(days=400))
    await D._fresh_redis()
    event.listen(Session, "before_flush", D._fill_now)
    try:
        async with SessionLocal() as s:
            admin = await auth_repo.user_by_email(s, D._mail("admin"))
            maru = await auth_repo.user_by_email(s, D._mail("maru"))
            if admin is None or maru is None:
                raise SystemExit("app.demo 시연 데이터(관리자 · 마루와벽)를 먼저 넣어 주세요.")
            namu = await _namu(s, admin, password, today)
            for local, name, back in CUSTS:
                cust, made = await D._v3_customer(s, local, name, password)
                if not made:
                    print("이미 있어요:", D._mail(local))
                    continue
                got = await _one(s, cust, today - timedelta(days=back), {"mokgong": namu, "dobae": maru}, off, today)
                await notify_service.mark_all_read(s, cust.id)
                print("만들었어요:", D._mail(local), name, f"/projects/{got['pid']}", got["deals"])
            await notify_service.mark_all_read(s, namu.id)
        for _ in range(D.MAX_SWEEP):
            if not await worker.sweep(now_utc()):
                break
    finally:
        event.remove(Session, "before_flush", D._fill_now)
        await engine.dispose()
        await D._fresh_redis()


asyncio.run(main())

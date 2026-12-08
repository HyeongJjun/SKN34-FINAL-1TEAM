"""dev 3000 한 번만(커밋 안 함): seed_mok_done.py 첫 판이 넣은 나무결목공 금액 바로잡기.
단가는 service로 다시 확인, c12 · c13 목공 가견적은 계산 엔진(_cards)으로 다시 세고, 견적서 금액은 from_entered로."""

import asyncio

from sqlalchemy import text

from app import demo as D
from app.auth import repository as auth_repo
from app.db import SessionLocal, engine
from app.quote.service import _money
from app.vendor import service as vendor_service
from app.vendor.schemas import PriceLineIn, PriceSetIn
from app.visit import service as visit_svc

PRICES = {
    "frame": 18000, "board": 12000, "ceiling_mat": 9000, "door": 90000, "casing": 4500,
    "door_mat": 180000, "molding": 7800, "molding_mat": 3000, "base": 3600, "base_mat": 2000,
}  # fmt: skip
AMOUNT = 920_000


async def main():
    await D._fresh_redis()
    try:
        async with SessionLocal() as s:
            namu = await auth_repo.user_by_email(s, "v3-namu@mitjip.test")
            lines = [PriceLineIn(key=k, unit_price=v) for k, v in PRICES.items()]
            await vendor_service.save_prices(s, namu, "mokgong", PriceSetIn(lines=lines))
            await vendor_service.confirm_prices(s, namu, "mokgong")
            m = _money(AMOUNT, "included", False)
            for local in ("c12", "c13"):
                cust = await auth_repo.user_by_email(s, D._mail(local))
                row = (await s.execute(text(
                    "select v.id, v.project_id from visits v join projects p on p.id = v.project_id "
                    "where p.owner_id = :u and v.trade = 'mokgong'"), {"u": cust.id})).one()  # fmt: skip
                p, std, ls = await visit_svc._standard(s, cust, row.project_id, "mokgong")
                card = (await visit_svc._cards(s, p, std, ls, "mokgong", [namu.id]))[namu.id]
                await s.execute(
                    text("update visits set estimate_total = :t, estimate_set_id = :sid where id = :id"),
                    {"t": card.total, "sid": card.set_id, "id": row.id},
                )
                await s.execute(
                    text("update vendor_quotes set entered_amount = :a, supply = :sp, vat = :v, total = :t "
                         "where visit_id = :id"),
                    {"a": AMOUNT, "sp": m.supply, "v": m.vat, "t": m.total, "id": row.id},
                )  # fmt: skip
                print(local, "가견적", card.total, "견적서", m.supply, m.vat, m.total)
            await s.commit()
    finally:
        await engine.dispose()
        await D._fresh_redis()


asyncio.run(main())

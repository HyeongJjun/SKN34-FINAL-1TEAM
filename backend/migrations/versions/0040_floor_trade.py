"""바닥(floor) 공정 더하기

Revision ID: 0040_floor_trade
Revises: 0039_thread_ro_expired
Create Date: 2026-11-29

- 공정 CHECK 9곳에 floor를 더해요
- 공사 공정 줄: 바닥은 바닥재 하나(jangpan · maru · deco)를 items에 둬요
- 업체 단가 묶음: 바닥은 floor_v1 묶음만 써요
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0040_floor_trade"
down_revision: str | Sequence[str] | None = "0039_thread_ro_expired"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD = "trade in ('dobae', 'mokgong')"
NEW = "trade in ('dobae', 'mokgong', 'floor')"
TRADE_TABLES = (
    "project_trades",
    "standard_quotes",
    "vendor_trades",
    "vendor_price_files",
    "vendor_price_sets",
    "shortlists",
    "visits",
    "deals",
)
MOK_KEYS = "'molding', 'base', 'door', 'flatten'"
FLOOR_KEYS = "'jangpan', 'maru', 'deco'"


def _trade(table: str, check: str) -> None:
    op.drop_constraint(op.f(f"ck_{table}_trade"), table, type_="check")
    op.create_check_constraint("trade", table, check)


def upgrade() -> None:
    for t in TRADE_TABLES:
        _trade(t, NEW)
    _trade("plan_steps", f"trade is null or {NEW}")

    op.drop_constraint(op.f("ck_project_trades_items"), "project_trades", type_="check")
    op.create_check_constraint(
        "items", "project_trades", "trade in ('mokgong', 'floor') or cardinality(items) = 0"
    )
    op.create_check_constraint(
        "floor_one", "project_trades", "trade <> 'floor' or cardinality(items) = 1"
    )
    op.drop_constraint(op.f("ck_project_trades_item_keys"), "project_trades", type_="check")
    op.create_check_constraint(
        "item_keys", "project_trades", f"items <@ array[{MOK_KEYS}, {FLOOR_KEYS}]::varchar[]"
    )

    op.drop_constraint(op.f("ck_vendor_price_sets_rows_ver"), "vendor_price_sets", type_="check")
    op.create_check_constraint(
        "rows_ver",
        "vendor_price_sets",
        "rows_ver in ('dobae_v2', 'dobae_v3', 'mokgong_v1', 'floor_v1')",
    )
    op.create_check_constraint(
        "rows_ver_floor", "vendor_price_sets", "(trade = 'floor') = (rows_ver = 'floor_v1')"
    )


def downgrade() -> None:
    # 바닥 행은 되돌릴 곳이 없어 지워요 (공사 · 업체 쪽 바닥 기록만)
    for t in (
        "plan_steps",
        "deals",
        "visits",
        "shortlists",
        "standard_quotes",
        "vendor_price_sets",
        "vendor_price_files",
        "vendor_trades",
        "project_trades",
    ):
        op.execute(f"delete from {t} where trade = 'floor'")

    op.drop_constraint(
        op.f("ck_vendor_price_sets_rows_ver_floor"), "vendor_price_sets", type_="check"
    )
    op.drop_constraint(op.f("ck_vendor_price_sets_rows_ver"), "vendor_price_sets", type_="check")
    op.create_check_constraint(
        "rows_ver", "vendor_price_sets", "rows_ver in ('dobae_v2', 'dobae_v3', 'mokgong_v1')"
    )

    op.drop_constraint(op.f("ck_project_trades_item_keys"), "project_trades", type_="check")
    op.create_check_constraint(
        "item_keys", "project_trades", f"items <@ array[{MOK_KEYS}]::varchar[]"
    )
    op.drop_constraint(op.f("ck_project_trades_floor_one"), "project_trades", type_="check")
    op.drop_constraint(op.f("ck_project_trades_items"), "project_trades", type_="check")
    op.create_check_constraint(
        "items", "project_trades", "trade = 'mokgong' or cardinality(items) = 0"
    )

    _trade("plan_steps", f"trade is null or {OLD}")
    for t in TRADE_TABLES:
        _trade(t, OLD)

"""대화에 고객 사정 메모 남기기

Revision ID: 0045_chat_memo
Revises: 0044_project_title
Create Date: 2026-12-03

- chats.memo: 문맥 해석이 고객 말로 확인한 사정 줄(8줄까지). 긴 대화에서 앞 이야기가 잘려도 남아요
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0045_chat_memo"
down_revision: str | Sequence[str] | None = "0044_project_title"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "chats",
        sa.Column(
            "memo", postgresql.ARRAY(sa.String(length=80)), server_default="{}", nullable=False
        ),
    )
    op.create_check_constraint("memo", "chats", "cardinality(memo) <= 8")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_chats_memo"), "chats", type_="check")
    op.drop_column("chats", "memo")

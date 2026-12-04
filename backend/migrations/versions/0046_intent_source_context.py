"""대화 줄 관문 출처에 문맥 해석(context) 더하기

Revision ID: 0046_intent_source_context
Revises: 0045_chat_memo
Create Date: 2026-12-03

- chat_messages.intent_source: 문맥 해석이 정한 길은 context로 적고 신뢰도는 비워요
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0046_intent_source_context"
down_revision: str | Sequence[str] | None = "0045_chat_memo"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD = "intent_source is null or intent_source in ('rule', 'model', 'jev', 'button')"
NEW = "intent_source is null or intent_source in ('rule', 'model', 'jev', 'button', 'context')"


def upgrade() -> None:
    op.drop_constraint(op.f("ck_chat_messages_intent_source"), "chat_messages", type_="check")
    op.create_check_constraint("intent_source", "chat_messages", NEW)


def downgrade() -> None:
    op.execute("UPDATE chat_messages SET intent_source = 'model' WHERE intent_source = 'context'")
    op.drop_constraint(op.f("ck_chat_messages_intent_source"), "chat_messages", type_="check")
    op.create_check_constraint("intent_source", "chat_messages", OLD)

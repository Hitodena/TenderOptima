"""Search snippet per request supplier; one reminder to silent suppliers.

request_suppliers.search_snippet keeps the text the search found about
the company for this query (shown under the domain while picking).
requests.remind_enabled / reminder_sent_at and
request_suppliers.reminded_at drive the single reminder to suppliers
that stay silent; users.reminder_text is the buyer's own reminder text.

Revision ID: d4e5r6m7n8d9
Revises: c3s4t5a6r7e8
Create Date: 2026-11-28 12:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d4e5r6m7n8d9"
down_revision: str | Sequence[str] | None = "c3s4t5a6r7e8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "request_suppliers",
        sa.Column("search_snippet", sa.Text(), nullable=True),
    )
    op.add_column(
        "request_suppliers",
        sa.Column("reminded_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "requests",
        sa.Column(
            "remind_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "requests",
        sa.Column(
            "reminder_sent_at", sa.DateTime(timezone=True), nullable=True
        ),
    )
    op.add_column(
        "users",
        sa.Column("reminder_text", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "reminder_text")
    op.drop_column("requests", "reminder_sent_at")
    op.drop_column("requests", "remind_enabled")
    op.drop_column("request_suppliers", "reminded_at")
    op.drop_column("request_suppliers", "search_snippet")

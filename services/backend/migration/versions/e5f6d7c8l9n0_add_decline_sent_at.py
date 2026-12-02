"""«Письмо остальным»: when the letter to a not chosen supplier went out.

request_suppliers.decline_sent_at is set when the letter is queued, so the
buyer never sends it twice to the same supplier.

Revision ID: e5f6d7c8l9n0
Revises: d4e5r6m7n8d9
Create Date: 2026-12-02 18:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e5f6d7c8l9n0"
down_revision: str | Sequence[str] | None = "d4e5r6m7n8d9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "request_suppliers",
        sa.Column(
            "decline_sent_at", sa.DateTime(timezone=True), nullable=True
        ),
    )


def downgrade() -> None:
    op.drop_column("request_suppliers", "decline_sent_at")

"""The request stage set by hand (Черновик / Сбор КП / Анализ).

requests.stage_override: NULL — the stage is worked out from the letters,
answers and the winner; a value — what the buyer chose.

Revision ID: f6g7s8t9o0v1
Revises: e5f6d7c8l9n0
Create Date: 2026-12-02 20:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f6g7s8t9o0v1"
down_revision: str | Sequence[str] | None = "e5f6d7c8l9n0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "requests",
        sa.Column("stage_override", sa.String(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("requests", "stage_override")

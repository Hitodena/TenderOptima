"""News end: shown until then; old outages end 24 h after they were posted.

news.show_until: NULL — until switched off. Existing «error» news get
created_at + 24 h, so an old outage banner stops showing right away.

Revision ID: h8i9n0e1w2s3
Revises: g7h8s9e0r1r2
Create Date: 2026-12-02 23:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "h8i9n0e1w2s3"
down_revision: str | Sequence[str] | None = "g7h8s9e0r1r2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "news",
        sa.Column("show_until", sa.DateTime(timezone=True), nullable=True),
    )
    op.execute(
        "UPDATE news SET show_until = created_at + interval '24 hours' "
        "WHERE severity = 'error'"
    )


def downgrade() -> None:
    op.drop_column("news", "show_until")

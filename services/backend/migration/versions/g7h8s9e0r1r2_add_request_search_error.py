"""Why the last supplier search failed; how relevant a found company is.

requests.search_error: text for the buyer after a search that failed even
after the automatic retries; NULL once a search goes through.
request_suppliers.relevance: relevant / adjacent / off from the model
(services.supplier_relevance); NULL — not rated.

Revision ID: g7h8s9e0r1r2
Revises: f6g7s8t9o0v1
Create Date: 2026-12-02 22:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "g7h8s9e0r1r2"
down_revision: str | Sequence[str] | None = "f6g7s8t9o0v1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "requests", sa.Column("search_error", sa.Text(), nullable=True)
    )
    op.add_column(
        "request_suppliers",
        sa.Column("relevance", sa.String(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("request_suppliers", "relevance")
    op.drop_column("requests", "search_error")

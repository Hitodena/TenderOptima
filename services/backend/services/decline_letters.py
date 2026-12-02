"""«Письмо остальным»: tell the other suppliers that another one was chosen.

Only after a winner is chosen, only to suppliers that answered, never to
the winner and never twice. Each supplier gets its own letter in its own
thread: one letter with every address would show competitors to each other.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import EmailMessage, RequestSupplier
from backend.enums import EmailMessageDirection


@dataclass(frozen=True)
class DeclineTargets:
    send: list[uuid.UUID]
    skipped: dict[str, str]


def select_decline_targets(
    rows: Iterable[Any],
    requested: Iterable[uuid.UUID],
    answered: set[uuid.UUID],
) -> DeclineTargets:
    """Which of the requested suppliers may get the letter, and why not."""
    by_id = {row.id: row for row in rows}
    send: list[uuid.UUID] = []
    skipped: dict[str, str] = {}
    seen: set[uuid.UUID] = set()
    for rs_id in requested:
        if rs_id in seen:
            continue
        seen.add(rs_id)
        row = by_id.get(rs_id)
        if row is None:
            skipped[str(rs_id)] = "not_in_request"
        elif row.is_winner:
            skipped[str(rs_id)] = "winner"
        elif row.decline_sent_at is not None:
            skipped[str(rs_id)] = "already_sent"
        elif rs_id not in answered:
            skipped[str(rs_id)] = "no_answer"
        else:
            send.append(rs_id)
    return DeclineTargets(send=send, skipped=skipped)


async def answered_supplier_ids(
    session: AsyncSession, request_id: uuid.UUID
) -> set[uuid.UUID]:
    """Suppliers of the request with at least one ordinary incoming letter."""
    stmt = (
        select(RequestSupplier.id)
        .join(
            EmailMessage,
            EmailMessage.request_supplier_id == RequestSupplier.id,
        )
        .where(
            RequestSupplier.request_id == request_id,
            EmailMessage.direction == EmailMessageDirection.INCOMING.value,
            EmailMessage.kind.is_(None),
        )
        .group_by(RequestSupplier.id)
        .having(func.count(EmailMessage.id) > 0)
    )
    return set((await session.execute(stmt)).scalars().all())


async def mark_decline_sent(
    session: AsyncSession, rs_ids: list[uuid.UUID]
) -> None:
    if not rs_ids:
        return
    await session.execute(
        update(RequestSupplier)
        .where(RequestSupplier.id.in_(rs_ids))
        .values(decline_sent_at=datetime.now(UTC))
    )
    await session.commit()

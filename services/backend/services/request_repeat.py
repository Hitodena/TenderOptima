"""«Повторить запрос»: a new request with the same letter and suppliers.

For regular purchases: the buyer gets a fresh request (its own thread,
tracking codes and comparison) with the old wording and the old circle of
suppliers already switched on, checks it and presses «Отправить запрос».
Nothing is sent here. Attachments are not copied: the buyer attaches the
current files again.
"""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.dao import RequestDAO, RequestSupplierDAO
from backend.db.models import Request
from backend.enums import RequestStatus, RequestSupplierStatus

# what the new request takes over from the old one
COPIED_FIELDS = (
    "query",
    "delivery_region",
    "is_multi_position",
    "description",
    "additional_params",
    "email_subject",
    "email_message",
    "remind_enabled",
)


_COPY_SUFFIX_RE = re.compile(r"\s*\((\d+)\)\s*$")


def copy_name(query: str, existing: list[str]) -> str:
    """«Гофрокоробки» → «Гофрокоробки (1)», then (2), (3)…

    Counted over the user's requests with the same name, so a copy of a
    copy continues the numbers instead of making «(1) (1)».
    """
    base = _COPY_SUFFIX_RE.sub("", query).strip()
    key = base.lower()
    taken = 0
    for name in existing:
        match = _COPY_SUFFIX_RE.search(name)
        if match and _COPY_SUFFIX_RE.sub("", name).strip().lower() == key:
            taken = max(taken, int(match.group(1)))
    return f"{base} ({taken + 1})"


def repeat_fields(old: Any) -> dict[str, Any]:
    """Fields of the new request: the old wording, a fresh draft state."""
    fields = {name: getattr(old, name) for name in COPIED_FIELDS}
    fields["status"] = RequestStatus.ACTIVE.value
    fields["is_demo"] = False
    return fields


def repeat_supplier_rows(old_rows: list[Any]) -> list[dict[str, Any]]:
    """One pending row per supplier; switched on as it was last time.

    A supplier listed twice (the same company found by two searches) is
    taken once, so nobody gets the letter twice.
    """
    seen: set[Any] = set()
    rows: list[dict[str, Any]] = []
    for old in old_rows:
        if old.supplier_id in seen:
            continue
        seen.add(old.supplier_id)
        rows.append(
            {
                "supplier_id": old.supplier_id,
                "sent_to_email": old.sent_to_email,
                "search_snippet": old.search_snippet,
                "sent_status": RequestSupplierStatus.PENDING,
                "is_enabled": bool(old.is_enabled),
            }
        )
    return rows


async def repeat_request(
    session: AsyncSession, old: Request, user_id: Any
) -> Request:
    """Create the copy with its suppliers; returns the new request."""
    fields = repeat_fields(old)
    mine = await RequestDAO.get_all(session, user_id=user_id)
    fields["query"] = copy_name(old.query, [r.query for r in mine])
    new = await RequestDAO.create(session, user_id=user_id, **fields)
    old_rows = await RequestSupplierDAO.get_all(session, request_id=old.id)
    for row in repeat_supplier_rows(old_rows):
        await RequestSupplierDAO.create(session, request_id=new.id, **row)
    return new

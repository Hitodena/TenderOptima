"""The request list as the buyer sees it: filter, sort, one page.

Done on the server over all of the user's requests, so page 2 continues
page 1 in the same order (the list is a few hundred rows at most).
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class RequestShow(StrEnum):
    ALL = "all"
    NEW = "new"  # «С новыми ответами»
    WAITING = "waiting"  # «Ждут ответов»
    DRAFT = "draft"  # «Не отправлены»


class RequestSort(StrEnum):
    ACTIVITY = "activity"  # new answers first, then the freshest activity
    CREATED_DESC = "created_desc"
    CREATED_ASC = "created_asc"
    NAME_ASC = "name_asc"
    NAME_DESC = "name_desc"
    STAGE = "stage"  # Черновик → Сбор КП → Анализ → Выбран → Закрыт


_STAGE_ORDER = {
    "searching": 0,
    "draft": 1,
    "collecting": 2,
    "analysis": 3,
    "chosen": 4,
    "closed": 5,
}
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def _ts(value: Any) -> datetime:
    if value is None:
        return _EPOCH
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value


def matches_show(r: Any, show: RequestShow) -> bool:
    sent = r.supplier_messages_sent or 0
    if show == RequestShow.NEW:
        return (r.supplier_messages_unread or 0) > 0
    if show == RequestShow.WAITING:
        return (
            sent > 0 and (r.supplier_messages_incoming_suppliers or 0) < sent
        )
    if show == RequestShow.DRAFT:
        return sent == 0 and (r.stage or "draft") in ("draft", "searching")
    return True


def sort_and_filter(
    rows: list[Any], show: RequestShow, sort: RequestSort
) -> list[Any]:
    kept = [r for r in rows if matches_show(r, show)]
    if sort == RequestSort.CREATED_ASC:
        return sorted(kept, key=lambda r: _ts(r.created_at))
    if sort == RequestSort.CREATED_DESC:
        return sorted(kept, key=lambda r: _ts(r.created_at), reverse=True)
    if sort in (RequestSort.NAME_ASC, RequestSort.NAME_DESC):
        return sorted(
            kept,
            key=lambda r: (r.query or "").strip().lower().replace("ё", "е"),
            reverse=sort == RequestSort.NAME_DESC,
        )
    if sort == RequestSort.STAGE:
        return sorted(
            kept,
            key=lambda r: (
                _STAGE_ORDER.get(r.stage or "", 9),
                -_ts(r.created_at).timestamp(),
            ),
        )
    return sorted(
        kept,
        key=lambda r: (
            (r.supplier_messages_unread or 0) > 0,
            _ts(r.last_reply_at or r.created_at),
        ),
        reverse=True,
    )

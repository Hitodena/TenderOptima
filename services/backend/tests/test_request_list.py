"""The request list: each filter and each sort, and page order."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from backend.utils.request_list import RequestShow as Sh
from backend.utils.request_list import RequestSort as So
from backend.utils.request_list import sort_and_filter


def req(
    name,
    day,
    *,
    stage="collecting",
    sent=0,
    answered=0,
    unread=0,
    reply_day=None,
):
    return SimpleNamespace(
        query=name,
        created_at=datetime(2026, 11, day, tzinfo=UTC),
        last_reply_at=datetime(2026, 11, reply_day, tzinfo=UTC)
        if reply_day
        else None,
        stage=stage,
        supplier_messages_sent=sent,
        supplier_messages_incoming_suppliers=answered,
        supplier_messages_unread=unread,
    )


A = req("Ёлки", 10, stage="draft")
B = req("картон", 20, sent=5, answered=2, reply_day=25)
C = req(
    "Арматура",
    15,
    sent=3,
    answered=3,
    unread=1,
    reply_day=21,
    stage="analysis",
)
D = req("Бумага", 5, stage="closed", sent=2, answered=2)
ALL = [A, B, C, D]


def names(rows):
    return [r.query for r in rows]


def test_activity_puts_unread_first_then_freshest() -> None:
    assert names(sort_and_filter(ALL, Sh.ALL, So.ACTIVITY)) == [
        "Арматура",
        "картон",
        "Ёлки",
        "Бумага",
    ]


def test_by_date_both_ways() -> None:
    assert names(sort_and_filter(ALL, Sh.ALL, So.CREATED_DESC)) == [
        "картон",
        "Арматура",
        "Ёлки",
        "Бумага",
    ]
    assert names(sort_and_filter(ALL, Sh.ALL, So.CREATED_ASC)) == [
        "Бумага",
        "Ёлки",
        "Арматура",
        "картон",
    ]


def test_by_name_ignores_case_and_yo() -> None:
    assert names(sort_and_filter(ALL, Sh.ALL, So.NAME_ASC)) == [
        "Арматура",
        "Бумага",
        "Ёлки",
        "картон",
    ]
    assert names(sort_and_filter(ALL, Sh.ALL, So.NAME_DESC)) == [
        "картон",
        "Ёлки",
        "Бумага",
        "Арматура",
    ]


def test_by_stage_in_work_order() -> None:
    assert names(sort_and_filter(ALL, Sh.ALL, So.STAGE)) == [
        "Ёлки",
        "картон",
        "Арматура",
        "Бумага",
    ]


@pytest.mark.parametrize(
    ("show", "expected"),
    [
        (Sh.NEW, ["Арматура"]),
        (Sh.WAITING, ["картон"]),
        (Sh.DRAFT, ["Ёлки"]),
        (Sh.ALL, ["Арматура", "картон", "Ёлки", "Бумага"]),
    ],
)
def test_filters(show, expected) -> None:
    assert names(sort_and_filter(ALL, show, So.ACTIVITY)) == expected


def test_empty_list() -> None:
    assert sort_and_filter([], Sh.ALL, So.NAME_ASC) == []

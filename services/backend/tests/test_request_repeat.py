"""«Повторить запрос»: what the copy takes over and what starts fresh."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

from backend.enums import RequestStatus, RequestSupplierStatus
from backend.services.request_repeat import (
    repeat_fields,
    repeat_supplier_rows,
)


def old_request(**over):
    base = dict(
        query="Гофрокоробки",
        delivery_region="Беларусь",
        is_multi_position=True,
        description="Позиция 1: короб 400×300×300, 1000 шт",
        additional_params=["Цена за единицу без НДС", "Сроки поставки"],
        email_subject="Запрос коммерческого предложения — Гофрокоробки",
        email_message="Добрый день. Просим прислать КП.",
        remind_enabled=True,
        status=RequestStatus.CLOSED.value,
        is_demo=False,
        reminder_sent_at="2026-11-30",
        attachment_paths=["old/tz.pdf"],
    )
    base.update(over)
    return SimpleNamespace(**base)


def row(supplier_id, enabled=True, status=RequestSupplierStatus.REPLIED):
    return SimpleNamespace(
        supplier_id=supplier_id,
        sent_to_email=f"{supplier_id}@example.by",
        search_snippet="Производитель гофротары",
        is_enabled=enabled,
        sent_status=status,
        is_winner=True,
        sent_at="2026-11-20",
    )


def test_the_letter_and_its_settings_are_copied() -> None:
    fields = repeat_fields(old_request())
    assert fields["query"] == "Гофрокоробки"
    assert fields["delivery_region"] == "Беларусь"
    assert fields["is_multi_position"] is True
    assert fields["description"].startswith("Позиция 1")
    assert fields["additional_params"] == [
        "Цена за единицу без НДС",
        "Сроки поставки",
    ]
    assert fields["email_subject"].endswith("Гофрокоробки")
    assert fields["email_message"] == "Добрый день. Просим прислать КП."
    assert fields["remind_enabled"] is True


def test_the_copy_starts_fresh() -> None:
    fields = repeat_fields(old_request())
    assert fields["status"] == RequestStatus.ACTIVE.value
    assert fields["is_demo"] is False
    # no sent reminder, no old files
    assert "reminder_sent_at" not in fields
    assert "attachment_paths" not in fields


def test_an_empty_letter_stays_empty() -> None:
    fields = repeat_fields(
        old_request(
            description=None, additional_params=None, email_message=None
        )
    )
    assert fields["description"] is None
    assert fields["additional_params"] is None
    assert fields["email_message"] is None


def test_suppliers_come_back_pending_and_switched_as_before() -> None:
    a, b = uuid.uuid4(), uuid.uuid4()
    rows = repeat_supplier_rows([row(a, enabled=True), row(b, enabled=False)])
    assert [r["supplier_id"] for r in rows] == [a, b]
    assert [r["is_enabled"] for r in rows] == [True, False]
    assert all(r["sent_status"] == RequestSupplierStatus.PENDING for r in rows)
    # winner, sent time and thread are not part of the copy
    assert all("is_winner" not in r and "sent_at" not in r for r in rows)
    assert rows[0]["sent_to_email"] == f"{a}@example.by"


def test_a_supplier_listed_twice_gets_one_letter() -> None:
    a = uuid.uuid4()
    rows = repeat_supplier_rows([row(a), row(a, enabled=False)])
    assert len(rows) == 1
    assert rows[0]["is_enabled"] is True


def test_no_suppliers_no_rows() -> None:
    assert repeat_supplier_rows([]) == []


def test_copy_name_numbers_the_copies() -> None:
    from backend.services.request_repeat import copy_name

    assert copy_name("Гофрокоробки", ["Гофрокоробки"]) == "Гофрокоробки (1)"
    assert (
        copy_name("Гофрокоробки", ["Гофрокоробки", "Гофрокоробки (1)"])
        == "Гофрокоробки (2)"
    )
    # a copy of a copy continues the numbers
    assert (
        copy_name("Гофрокоробки (2)", ["Гофрокоробки", "гофрокоробки (2)"])
        == "Гофрокоробки (3)"
    )
    # another request with brackets in its name is not counted
    assert copy_name("Плёнка", ["Плёнка 500 (7)"]) == "Плёнка (1)"

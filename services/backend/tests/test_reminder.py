"""The one reminder to silent suppliers: text, date and delay."""

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from backend.celery_app.tasks.email_tasks import reminder_still_needed
from backend.utils.reminder import (
    DEFAULT_REMINDER_TEXT,
    add_working_days,
    effective_reminder_text,
    format_letter_date,
    reminder_due,
    render_reminder,
)


def test_default_text_is_the_agreed_one():
    assert DEFAULT_REMINDER_TEXT == (
        "Добрый день.\n\n"
        "Напоминаем о нашем запросе от {дата}. В ожидании обратной связи."
    )


@pytest.mark.parametrize("saved", [None, "", "   \n "])
def test_empty_saved_text_falls_back_to_default(saved):
    assert effective_reminder_text(saved) == DEFAULT_REMINDER_TEXT


def test_own_text_is_used_and_trimmed():
    assert effective_reminder_text("  Своё {дата}  ") == "Своё {дата}"


@pytest.mark.parametrize(
    ("day", "month", "expected"),
    [(25, 11, "25 ноября"), (1, 1, "1 января"), (31, 12, "31 декабря")],
)
def test_letter_date(day, month, expected):
    assert format_letter_date(datetime(2026, month, day).date()) == expected


def test_render_puts_first_letter_date_in_minsk_time():
    # 22:30 UTC on the 24th is already the 25th in Minsk (UTC+3)
    first = datetime(2026, 11, 24, 22, 30, tzinfo=UTC)
    body = render_reminder(None, first)
    assert "от 25 ноября." in body
    assert "{дата}" not in body


def test_render_own_text_without_placeholder_stays_as_is():
    first = datetime(2026, 11, 25, 9, 0, tzinfo=UTC)
    assert render_reminder("Ждём ответа", first) == "Ждём ответа"


def test_render_replaces_every_placeholder():
    first = datetime(2026, 11, 25, 9, 0, tzinfo=UTC)
    body = render_reminder("{дата} и снова {дата}", first)
    assert body == "25 ноября и снова 25 ноября"


@pytest.mark.parametrize(
    ("start", "expected"),
    [
        # Wednesday -> Monday (Sat, Sun skipped)
        (datetime(2026, 11, 25, 9, tzinfo=UTC), datetime(2026, 11, 30, 9)),
        # Monday -> Thursday
        (datetime(2026, 11, 23, 9, tzinfo=UTC), datetime(2026, 11, 26, 9)),
        # Friday -> Wednesday
        (datetime(2026, 11, 27, 9, tzinfo=UTC), datetime(2026, 12, 2, 9)),
        # sent on Saturday -> Wednesday
        (datetime(2026, 11, 28, 9, tzinfo=UTC), datetime(2026, 12, 2, 9)),
    ],
)
def test_three_working_days(start, expected):
    assert add_working_days(start, 3) == expected.replace(tzinfo=UTC)


def test_reminder_due_boundaries():
    first = datetime(2026, 11, 25, 9, tzinfo=UTC)  # Wednesday
    assert not reminder_due(first, datetime(2026, 11, 30, 8, 59, tzinfo=UTC))
    assert reminder_due(first, datetime(2026, 11, 30, 9, 0, tzinfo=UTC))
    assert reminder_due(first, datetime(2026, 12, 5, tzinfo=UTC))


def _rs(**kw):
    base = {
        "sent_status": "sent",
        "reminded_at": None,
        "sent_at": datetime(2026, 11, 25, tzinfo=UTC),
    }
    base.update(kw)
    return SimpleNamespace(**base)


def test_silent_supplier_gets_reminder():
    assert reminder_still_needed(_rs())


@pytest.mark.parametrize(
    "change",
    [
        {"sent_status": "replied"},  # answered (or we already wrote)
        {"sent_status": "failed"},  # the letter did not go out
        {"sent_status": "pending"},  # never mailed
        {"reminded_at": datetime(2026, 11, 30, tzinfo=UTC)},  # already done
        {"sent_at": None},
    ],
)
def test_no_reminder(change):
    assert not reminder_still_needed(_rs(**change))

"""The one reminder to suppliers that stay silent after a mailing.

The buyer switches it on at the letter check step. A few working days
after the first letter went out, every supplier that got the letter and
has not written back receives one short letter in the same thread. The
text is the buyer's own (``User.reminder_text``, one for all requests) or
the default; ``{дата}`` becomes the day the first letter went out.
"""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

REMINDER_DATE_PLACEHOLDER = "{дата}"

DEFAULT_REMINDER_TEXT = (
    "Добрый день.\n\n"
    f"Напоминаем о нашем запросе от {REMINDER_DATE_PLACEHOLDER}. "
    "В ожидании обратной связи."
)

REMINDER_TEXT_MAX_LENGTH = 2000

# working days between the first letter and the reminder
REMINDER_AFTER_WORKING_DAYS = 3

# dates in letters are the buyer's local dates (Belarus first)
LETTER_TIMEZONE = ZoneInfo("Europe/Minsk")

_MONTHS_GENITIVE = (
    "января",
    "февраля",
    "марта",
    "апреля",
    "мая",
    "июня",
    "июля",
    "августа",
    "сентября",
    "октября",
    "ноября",
    "декабря",
)


def format_letter_date(value: date) -> str:
    """``25 ноября`` — the way a date reads inside a Russian letter."""
    return f"{value.day} {_MONTHS_GENITIVE[value.month - 1]}"


def effective_reminder_text(saved: str | None) -> str:
    """The buyer's own text, or the default when none is saved."""
    if saved and saved.strip():
        return saved.strip()
    return DEFAULT_REMINDER_TEXT


def render_reminder(text: str | None, first_sent_at: datetime) -> str:
    """The reminder body with the date of the first letter filled in."""
    local_day = first_sent_at.astimezone(LETTER_TIMEZONE).date()
    return effective_reminder_text(text).replace(
        REMINDER_DATE_PLACEHOLDER, format_letter_date(local_day)
    )


def add_working_days(start: datetime, days: int) -> datetime:
    """``start`` moved forward by ``days`` working days (Mon–Fri).

    The time of day stays the same; Saturdays and Sundays are skipped.
    Public holidays are not taken into account.
    """
    current = start
    left = days
    while left > 0:
        current += timedelta(days=1)
        if current.astimezone(LETTER_TIMEZONE).weekday() < 5:
            left -= 1
    return current


def reminder_due(first_sent_at: datetime, now: datetime) -> bool:
    """True once the reminder delay has passed since the first letter."""
    return now >= add_working_days(first_sent_at, REMINDER_AFTER_WORKING_DAYS)


def reminder_letter(
    reminder: str,
    *,
    signature: str | None,
    first_letter: str | None,
    first_sent_at: datetime | None,
    subject: str | None,
    sender: str | None,
) -> str:
    """The reminder with the buyer's details and the first letter quoted.

    The first letter may never have reached the supplier, so it goes again
    under the reminder, the way mail apps forward one (owner 2026-12-03).
    The signature (company details) is added when the reminder text does
    not carry it already.
    """
    parts = [reminder.strip()]
    sign = (signature or "").strip()
    if sign and sign not in reminder:
        parts.append(sign)
    original = (first_letter or "").strip()
    if original:
        head = ["-------- Исходное письмо --------"]
        if sender:
            head.append(f"От: {sender}")
        if first_sent_at is not None:
            local = first_sent_at.astimezone(LETTER_TIMEZONE)
            head.append(
                f"Дата: {format_letter_date(local.date())} {local:%Y}, {local:%H:%M}"
            )
        if subject:
            head.append(f"Тема: {subject}")
        parts.append("\n".join(head) + "\n\n" + original)
    return "\n\n".join(parts) + "\n"

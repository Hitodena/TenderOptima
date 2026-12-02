"""Which announcements a user still sees (owner 2026-12-02).

A banner about an outage from October hung for every new user: news had
no end. Now each has «show until»; an outage («error») lasts 24 hours by
default, and a user who signed up after it never sees it.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

DEFAULT_HOURS = {"error": 24}  # info / warning: until switched off


def show_until_for(
    severity: str, hours: int | None, now: datetime
) -> datetime | None:
    """End of showing: the given hours, else the default for the kind.

    ``hours=0`` — no end (until switched off by hand).
    """
    if hours is None:
        hours = DEFAULT_HOURS.get(severity)
    if not hours:
        return None
    return now + timedelta(hours=hours)


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def is_visible(
    *,
    severity: str,
    is_active: bool,
    created_at: datetime,
    show_until: datetime | None,
    user_created_at: datetime | None,
    now: datetime,
) -> bool:
    if not is_active:
        return False
    if show_until is not None and _aware(show_until) <= _aware(now):
        return False
    # an outage that happened before the user came is not their news
    return not (
        severity == "error"
        and user_created_at is not None
        and _aware(created_at) < _aware(user_created_at)
    )

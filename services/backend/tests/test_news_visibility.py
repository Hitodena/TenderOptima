"""News end: outages for 24 h, not for newcomers; others until switched off."""

from datetime import UTC, datetime, timedelta

import pytest

from backend.utils.news_visibility import is_visible, show_until_for

NOW = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)


def test_an_outage_lasts_24_hours_by_default() -> None:
    assert show_until_for("error", None, NOW) == NOW + timedelta(hours=24)


@pytest.mark.parametrize("severity", ["info", "warning"])
def test_other_news_until_switched_off(severity) -> None:
    assert show_until_for(severity, None, NOW) is None


def test_hours_can_be_set_and_zero_means_no_end() -> None:
    assert show_until_for("warning", 6, NOW) == NOW + timedelta(hours=6)
    assert show_until_for("error", 0, NOW) is None


def visible(**over) -> bool:
    base = dict(
        severity="error",
        is_active=True,
        created_at=NOW - timedelta(hours=2),
        show_until=NOW + timedelta(hours=22),
        user_created_at=NOW - timedelta(days=30),
        now=NOW,
    )
    base.update(over)
    return is_visible(**base)


def test_a_fresh_outage_is_shown() -> None:
    assert visible()


def test_an_ended_outage_is_not() -> None:
    assert not visible(show_until=NOW - timedelta(minutes=1))


def test_an_outage_from_before_signup_is_not_shown_to_a_newcomer() -> None:
    assert not visible(user_created_at=NOW - timedelta(hours=1))


def test_other_news_reach_newcomers() -> None:
    assert visible(severity="info", user_created_at=NOW, show_until=None)


def test_switched_off_is_never_shown() -> None:
    assert not visible(is_active=False)


def test_naive_dates_from_the_database_are_fine() -> None:
    assert visible(
        created_at=(NOW - timedelta(hours=2)).replace(tzinfo=None),
        show_until=(NOW + timedelta(hours=1)).replace(tzinfo=None),
    )

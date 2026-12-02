"""A failed search: try again or tell the buyer at once."""

import pytest

from backend.celery_app.tasks.parser_tasks import (
    search_error_for_buyer,
    search_failure_kind,
)


@pytest.mark.parametrize(
    "detail",
    [
        "Yandex search failed: POST gave up after 5 retries (page=0); Yandex answered status=429: Too many requests",
        "Yandex search failed: POST gave up after 5 retries (page=0); Yandex answered no response: timeout",
        "Server disconnected without sending a response.",
        "Yandex search failed: POST gave up after 5 retries (page=0); Yandex answered status=503: unavailable",
    ],
)
def test_passing_failures_are_tried_again(detail) -> None:
    assert search_failure_kind(detail, 500) == "retry"


@pytest.mark.parametrize("code", ["400", "401", "402", "403"])
def test_key_rights_or_money_are_not(code) -> None:
    detail = f"Yandex search failed: …; Yandex answered status={code}: denied"
    assert search_failure_kind(detail, 500) == "fatal"


def test_the_buyer_gets_words_not_codes() -> None:
    for kind in ("retry", "fatal"):
        text = search_error_for_buyer(kind)
        assert "status" not in text and "Yandex" not in text
        assert text.startswith("Поиск")

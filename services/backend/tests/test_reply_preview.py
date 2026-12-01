"""The first words of the newest supplier letter in the request list."""

from types import SimpleNamespace

import pytest

from backend.api.user_requests.schemas import (
    REPLY_PREVIEW_LENGTH,
    RequestResponse,
    reply_preview,
)


@pytest.mark.parametrize("body", [None, "", "  \n\t "])
def test_no_text_no_preview(body):
    assert reply_preview(body) is None


def test_lines_join_into_one():
    assert reply_preview("Добрый день!\n\nЦена 12 400 BYN.") == (
        "Добрый день! Цена 12 400 BYN."
    )


def test_long_letter_cut_on_a_word():
    text = reply_preview("слово " * 100)
    assert text.endswith("…")
    assert len(text) <= REPLY_PREVIEW_LENGTH + 1
    assert "  " not in text


def test_short_letter_stays_whole():
    assert reply_preview("Нет в наличии") == "Нет в наличии"


def test_request_response_carries_last_reply():
    import uuid
    from datetime import UTC, datetime

    request = SimpleNamespace(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        query="Гофрокоробки",
        status="completed",
        delivery_region="Беларусь",
        description=None,
        created_at=datetime(2026, 11, 25, tzinfo=UTC),
        additional_params=None,
        email_message=None,
        email_subject=None,
        attachment_paths=None,
        is_multi_position=False,
        is_demo=False,
        remind_enabled=False,
        reminder_sent_at=None,
    )
    reply = SimpleNamespace(
        from_email="sales@fsu.by",
        received_at=datetime(2026, 11, 26, 9, 15, tzinfo=UTC),
        raw_body="Здравствуйте.\nЦена 13 950 BYN, срок 7 дней.",
    )
    row = RequestResponse.from_model(request, last_reply=reply)
    assert row.last_reply_from == "sales@fsu.by"
    assert row.last_reply_at == reply.received_at
    assert (
        row.last_reply_preview == "Здравствуйте. Цена 13 950 BYN, срок 7 дней."
    )

    empty = RequestResponse.from_model(request)
    assert empty.last_reply_from is None
    assert empty.last_reply_preview is None

"""The reminder carries the buyer's details and the first letter again."""

from datetime import UTC, datetime

from backend.utils.reminder import reminder_letter

SENT = datetime(2026, 12, 1, 9, 30, tzinfo=UTC)  # 12:30 in Minsk


def test_reminder_signature_and_first_letter() -> None:
    text = reminder_letter(
        "Добрый день.\n\nНапоминаем о нашем запросе от 1 декабря.",
        signature="С уважением,\nООО «Стенд», УНП 123",
        first_letter="Добрый день.\n\nПросим КП на кварцевое стекло.",
        first_sent_at=SENT,
        subject="Запрос КП — кварцевое стекло [TID-abc]",
        sender="ООО «Стенд»",
    )
    assert text.startswith("Добрый день.\n\nНапоминаем")
    assert (
        "С уважением,\nООО «Стенд», УНП 123\n\n-------- Исходное письмо --------"
        in text
    )
    assert "Дата: 1 декабря 2026, 12:30" in text
    assert "Тема: Запрос КП — кварцевое стекло [TID-abc]" in text
    assert text.rstrip().endswith("Просим КП на кварцевое стекло.")


def test_signature_already_in_the_text_is_not_doubled() -> None:
    text = reminder_letter(
        "Напоминаем.\n\nООО «Стенд»",
        signature="ООО «Стенд»",
        first_letter=None,
        first_sent_at=None,
        subject=None,
        sender=None,
    )
    assert text == "Напоминаем.\n\nООО «Стенд»\n"


def test_no_first_letter_saved() -> None:
    text = reminder_letter(
        "Напоминаем.",
        signature="",
        first_letter="  ",
        first_sent_at=SENT,
        subject="Т",
        sender="С",
    )
    assert "Исходное письмо" not in text

"""One MIME builder for every outgoing letter."""

import email

from backend.utils.email_outgoing import build_message, load_attachments


def _parse(msg):
    return email.message_from_string(msg.as_string())


def test_plain_letter_is_single_part():
    msg = build_message("Текст", headers={"Subject": "Тема"})
    assert msg.get_content_type() == "text/plain"
    assert msg.get_payload(decode=True).decode() == "Текст"
    assert (
        str(
            email.header.make_header(
                email.header.decode_header(_parse(msg)["Subject"])
            )
        )
        == "Тема"
    )


def test_cyrillic_filename_roundtrips():
    name = 'Счёт №5 "итог".pdf'
    msg = build_message("x", attachments=[{"filename": name, "data": b"%PDF"}])
    parsed = _parse(msg)
    files = [p for p in parsed.walk() if p.get_filename()]
    assert [p.get_filename() for p in files] == [name]
    assert files[0].get_payload(decode=True) == b"%PDF"


def test_html_with_attachment_is_mixed_over_alternative():
    msg = build_message(
        "p",
        html="<p>p</p>",
        attachments=[{"filename": "a.txt", "data": b"a"}],
    )
    assert msg.get_content_type() == "multipart/mixed"
    body = msg.get_payload()[0]
    assert body.get_content_type() == "multipart/alternative"
    assert [p.get_content_type() for p in body.get_payload()] == [
        "text/plain",
        "text/html",
    ]


def test_html_without_attachments_is_alternative():
    msg = build_message("p", html="<p>p</p>")
    assert msg.get_content_type() == "multipart/alternative"


def test_plain_with_attachment_is_mixed():
    msg = build_message("p", attachments=[{"filename": "a.txt", "data": b"a"}])
    assert msg.get_content_type() == "multipart/mixed"
    assert msg.get_payload()[0].get_content_type() == "text/plain"


def test_none_header_is_skipped():
    msg = build_message(
        "x",
        headers={"In-Reply-To": None, "References": None, "Subject": "S"},
    )
    assert "In-Reply-To" not in msg
    assert "References" not in msg
    assert msg["Subject"] == "S"


def test_subtype_is_used():
    msg = build_message(
        "x",
        attachments=[{"filename": "d.pdf", "data": b"1", "subtype": "pdf"}],
    )
    assert msg.get_payload()[1].get_content_type() == "application/pdf"


def test_load_attachments_strips_upload_prefix_and_skips_missing(tmp_path):
    stored = tmp_path / ("a" * 32 + "_Смета.xlsx")
    stored.write_bytes(b"x")
    got = load_attachments([str(stored), str(tmp_path / "missing.pdf")])
    assert [(a["filename"], a["data"]) for a in got] == [("Смета.xlsx", b"x")]
    assert got[0]["path"] == str(stored)


def test_load_attachments_of_nothing():
    assert load_attachments(None) == []
    assert load_attachments([]) == []


def test_send_message_keeps_addresses_validation_rejects(monkeypatch):
    import smtplib

    from backend.utils.email_outgoing import send_message
    from backend.utils.user_email_credentials import SmtpCredentials

    sent = []

    class FakeSMTP:
        def __init__(self, *args, **kwargs):
            pass

        ehlo = starttls = login = quit = lambda self, *a: None

        def sendmail(self, from_addr, to_addr, msg):
            sent.append(to_addr)

    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    creds = SmtpCredentials("smtp.x", 587, "me@x.ru", "p")
    send_message(build_message("x"), "ops@corp.local", creds)
    send_message(build_message("x"), "a@база-дров.бел", creds)
    idn = "база-дров.бел".encode("idna").decode()
    assert sent == ["ops@corp.local", f"a@{idn}"]

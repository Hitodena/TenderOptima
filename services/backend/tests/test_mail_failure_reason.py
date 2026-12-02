"""Failed mailbox checks are sorted into reasons the site can explain."""

import imaplib
import smtplib
import socket
import ssl
from unittest.mock import patch

import pytest

from backend.services import mail_account_verification as mv
from backend.utils.user_email_credentials import (
    ImapCredentials,
    SmtpCredentials,
)

# replies captured from the real servers on 2026-12-02 with a wrong password
MAILRU_IMAP = imaplib.IMAP4.error(
    "b'[AUTHENTICATIONFAILED] NEOBHODIM parol prilozheniya "
    "https://help.mail.ru/mail/security/protection/external / "
    "Application password is REQUIRED'"
)
MAILRU_SMTP = smtplib.SMTPAuthenticationError(
    535,
    b"5.7.0 NEOBHODIM parol prilozheniya https://help.mail.ru/mail/security/"
    b"protection/external / Application password is REQUIRED",
)
YANDEX_IMAP = imaplib.IMAP4.error(
    "b'[AUTHENTICATIONFAILED] LOGIN invalid credentials or IMAP is disabled'"
)
YANDEX_SMTP = smtplib.SMTPAuthenticationError(
    535, b"5.7.8 Error: authentication failed: Invalid user or password!"
)
GMAIL_IMAP = imaplib.IMAP4.error(
    "b'[AUTHENTICATIONFAILED] Invalid credentials (Failure)'"
)


@pytest.mark.parametrize(
    ("exc", "reason"),
    [
        (MAILRU_IMAP, "app_password_required"),
        (MAILRU_SMTP, "app_password_required"),
        (YANDEX_IMAP, "auth_failed"),
        (YANDEX_SMTP, "auth_failed"),
        (GMAIL_IMAP, "auth_failed"),
        (
            smtplib.SMTPServerDisconnected("Connection unexpectedly closed"),
            "auth_failed",
        ),
        (TimeoutError("timed out"), "unreachable"),
        (TimeoutError(), "unreachable"),
        (socket.gaierror(11001, "getaddrinfo failed"), "unreachable"),
        (ConnectionRefusedError(), "unreachable"),
        (ssl.SSLError("wrong version number"), "unreachable"),
        (OSError("network is unreachable"), "unreachable"),
        (RuntimeError("anything else"), "auth_failed"),
    ],
)
def test_classify_failure(exc, reason):
    assert mv.classify_failure(exc) == reason


SMTP = SmtpCredentials(host="smtp.x", port=465, user="a@x.ru", password="p")
IMAP = ImapCredentials(host="imap.x", port=993, user="a@x.ru", password="p")


def _run(smtp_exc, imap_exc):
    def smtp(_):
        if smtp_exc:
            raise smtp_exc

    def imap(_):
        if imap_exc:
            raise imap_exc

    with (
        patch.object(mv, "verify_smtp_credentials", smtp),
        patch.object(mv, "verify_imap_credentials", imap),
    ):
        return mv._verify(SMTP, IMAP)


def test_both_ok_has_no_reason():
    res = _run(None, None)
    assert res.availability and res.reason is None and res.last_error is None


def test_most_telling_reason_wins():
    # Mail.ru names the cause on IMAP even when SMTP only timed out
    assert _run(TimeoutError(), MAILRU_IMAP).reason == "app_password_required"
    assert _run(YANDEX_SMTP, TimeoutError()).reason == "auth_failed"


def test_one_side_failing():
    res = _run(None, YANDEX_IMAP)
    assert not res.availability
    assert res.smtp_available and not res.imap_available
    assert res.reason == "auth_failed"
    res = _run(TimeoutError(), None)
    assert res.reason == "unreachable"


def test_server_text_never_leaks_into_last_error():
    res = _run(MAILRU_SMTP, MAILRU_IMAP)
    assert "parol" not in (res.last_error or "").lower()
    assert "help.mail.ru" not in (res.last_error or "")

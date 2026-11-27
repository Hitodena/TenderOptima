"""Building and sending every letter we send (RFQ, replies, forwards, system mail)."""

from __future__ import annotations

import email.message
import mimetypes
import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from loguru import logger

from backend.utils.email_utils import encode_recipient_for_smtp
from backend.utils.user_email_credentials import (
    SmtpCredentials,
    smtp_connection,
)

_TRACKING_TOKEN = re.compile(r"\s*\[TID-[A-Za-z0-9]{6,12}\]", re.IGNORECASE)


def strip_tracking(text: str | None) -> str:
    """Drop [TID-…] tokens.

    A forward to a colleague must not carry the supplier's tracking token,
    otherwise the colleague's answer would be filed as the supplier's reply.
    """
    return _TRACKING_TOKEN.sub("", text or "")


def build_forward_text(
    *,
    comment: str,
    sender_name: str,
    sender_email: str | None,
    received_at: datetime | None,
    subject: str | None,
    body: str,
) -> str:
    """Plain-text forward in the usual mail-client layout."""
    when = received_at.strftime("%d.%m.%Y %H:%M") if received_at else "—"
    sender = f"{sender_name} <{sender_email}>" if sender_email else sender_name
    head = [
        "---------- Пересланное сообщение ----------",
        f"От: {sender}",
        f"Дата: {when}",
        f"Тема: {strip_tracking(subject).strip()}",
        "",
    ]
    parts = [comment.strip(), ""] if comment and comment.strip() else []
    return "\n".join(parts + head) + "\n" + strip_tracking(body).strip() + "\n"


def forward_subject(subject: str | None) -> str:
    clean = strip_tracking(subject).strip()
    return f"Fwd: {clean or 'письмо поставщика'}"


def attachment_records(att_data: list[dict]) -> list[dict] | None:
    """JSON-safe attachment list for email_messages.attachments.

    The prepared items carry the file bytes for SMTP; the database keeps the
    same shape as incoming letters (name, type, size, path), never the bytes.
    """
    records = [
        {
            "filename": att["filename"],
            "content_type": mimetypes.guess_type(att["filename"])[0],
            "size": len(att["data"]),
            "path": att.get("path"),
        }
        for att in att_data
    ]
    return records or None


_UPLOAD_PREFIX = re.compile(r"^[0-9a-fA-F]{32}_")


def load_attachments(paths: list[str] | None) -> list[dict]:
    """Read stored files as ``{"filename", "data", "path"}`` dicts.

    The 32-hex upload prefix is dropped from the name. Missing or
    unreadable files are skipped with a warning: the letter goes without
    them.
    """
    attachments: list[dict] = []
    for raw in paths or []:
        path = Path(raw)
        if not path.is_file():
            logger.warning("Attachment missing", path=str(path))
            continue
        try:
            data = path.read_bytes()
        except Exception as exc:
            logger.warning(
                "Failed to read attachment", path=str(path), error=str(exc)
            )
            continue
        attachments.append(
            {
                "filename": _UPLOAD_PREFIX.sub("", path.name, count=1),
                "data": data,
                "path": str(path),
            }
        )
    return attachments


def build_message(
    plain: str,
    *,
    html: str | None = None,
    attachments: Sequence[dict] = (),
    headers: Mapping[str, str | None] | None = None,
) -> email.message.Message:
    """One letter: plain text, optional HTML alternative, attachments.

    Attachments are ``{"filename", "data"}`` dicts with an optional
    ``"subtype"`` of ``application/*`` (default ``octet-stream``); names are
    RFC 2231 encoded so Cyrillic and quotes survive. Headers are set in the
    given order; a ``None`` value is skipped.
    """
    body: email.message.Message = MIMEText(plain, "plain", "utf-8")
    if html is not None:
        body = MIMEMultipart("alternative")
        body.attach(MIMEText(plain, "plain", "utf-8"))
        body.attach(MIMEText(html, "html", "utf-8"))
    msg = body
    if attachments:
        msg = MIMEMultipart("mixed")
        msg.attach(body)
        for att in attachments:
            part = MIMEBase("application", att.get("subtype", "octet-stream"))
            part.set_payload(att["data"])
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                "attachment",
                filename=("utf-8", "", att["filename"]),
            )
            msg.attach(part)
    for name, value in (headers or {}).items():
        if value is not None:
            msg[name] = value
    return msg


def send_message(
    msg: email.message.Message, recipient: str, creds: SmtpCredentials
) -> None:
    """Send one letter over a fresh SMTP connection."""
    try:
        envelope = encode_recipient_for_smtp(recipient)
    except ValueError:
        # validation also rejects working addresses (corp.local, display
        # names); let the SMTP server decide, as sendmail did before
        envelope = recipient
    with smtp_connection(creds) as smtp:
        smtp.sendmail(creds.user, envelope, msg.as_string())

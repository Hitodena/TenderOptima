"""Reply and custom email in a supplier thread, end to end with fakes."""

import email
import smtplib
from contextlib import asynccontextmanager
from email.header import decode_header, make_header
from types import SimpleNamespace
from uuid import uuid4

import pytest

from backend.celery_app.tasks import email_tasks
from backend.enums import EmailMessageDirection, RequestSupplierStatus
from backend.utils.user_email_credentials import SmtpCredentials


class FakeSMTP:
    sent: list[tuple[str, str, str]] = []

    def __init__(self, *args, **kwargs):
        pass

    def ehlo(self):
        pass

    def starttls(self):
        pass

    def login(self, *args):
        pass

    def quit(self):
        pass

    def sendmail(self, from_addr, to_addr, msg):
        FakeSMTP.sent.append((from_addr, to_addr, msg))


class FakeTask:
    def retry(self, exc):
        return exc


def _header(msg, name: str) -> str:
    return str(make_header(decode_header(msg[name])))


@pytest.fixture
def world(monkeypatch):
    FakeSMTP.sent = []
    user = SimpleNamespace(company_name="ООО Тест", mail_account_id=uuid4())
    request = SimpleNamespace(
        user=user, email_subject=None, query="Кабель ВВГ"
    )
    rs = SimpleNamespace(
        id=uuid4(),
        tracking_id="T1",
        smtp_message_id="<m1@x>",
        sent_to_email="s@x.ru",
        supplier=SimpleNamespace(main_email="main@x.ru"),
        request=request,
    )
    state = SimpleNamespace(rs=rs, created=[], marked=[], quota=True)

    @asynccontextmanager
    async def session():
        yield object()

    async def get_rs(session, rs_id):
        return state.rs if rs_id == rs.id else None

    async def quota(session, user, count=1):
        return state.quota

    async def get_account(session, account_id):
        return SimpleNamespace(id=uuid4())

    async def get_thread(session, rs_id, dialogue_only=False):
        return []

    async def create(session, **values):
        state.created.append(values)

    async def mark(session, rs_id, status, **kwargs):
        state.marked.append(status)

    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(
        email_tasks,
        "get_db_manager",
        lambda: SimpleNamespace(session=session),
    )
    monkeypatch.setattr(email_tasks.RequestSupplierDAO, "get_by_id", get_rs)
    monkeypatch.setattr(email_tasks, "worker_can_send_emails", quota)
    monkeypatch.setattr(email_tasks.MailAccountDAO, "get_by_id", get_account)
    monkeypatch.setattr(
        email_tasks,
        "resolve_smtp_credentials",
        lambda account: SmtpCredentials("smtp.x", 587, "me@x.ru", "p"),
    )
    monkeypatch.setattr(
        email_tasks.EmailMessageDAO,
        "get_thread_by_request_supplier_id",
        get_thread,
    )
    monkeypatch.setattr(email_tasks.EmailMessageDAO, "create", create)
    monkeypatch.setattr(email_tasks, "_mark_rs_status", mark)
    return state


async def _call(task, *args):
    return await task.run.__wrapped__(FakeTask(), *args)


@pytest.mark.asyncio
async def test_reply_without_thread_history(world):
    result = await _call(email_tasks.send_reply, str(world.rs.id), "Ответ")

    assert result["status"] == "sent"
    assert "subject" not in result
    [(from_addr, to_addr, raw)] = FakeSMTP.sent
    assert (from_addr, to_addr) == ("me@x.ru", "s@x.ru")
    sent = email.message_from_string(raw)
    assert sent["To"] == "s@x.ru"
    assert sent["In-Reply-To"] == "<m1@x>"
    assert sent["References"] == "<m1@x>"
    assert sent["Message-ID"] == result["message_id"]
    assert _header(sent, "Subject") == (
        "Re: Запрос коммерческого предложения — Кабель ВВГ [TID-T1]"
    )
    assert _header(sent, "From") == "ООО Тест <me@x.ru>"
    [created] = world.created
    assert created["direction"] == EmailMessageDirection.OUTGOING
    assert created["in_reply_to"] == "<m1@x>"
    assert created["raw_body"] == "Ответ"
    assert world.marked == [RequestSupplierStatus.REPLIED]


@pytest.mark.asyncio
async def test_custom_email_keeps_thread_subject(world):
    result = await _call(
        email_tasks.send_custom_email,
        str(world.rs.id),
        "Моя тема",
        "Текст",
    )

    assert result["status"] == "sent"
    sent = email.message_from_string(FakeSMTP.sent[0][2])
    assert result["subject"] == _header(sent, "Subject")
    assert result["subject"] != "Моя тема"
    assert world.created[0]["subject"] == result["subject"]
    assert world.marked == [RequestSupplierStatus.REPLIED]


@pytest.mark.asyncio
async def test_quota_exhausted_sends_nothing(world):
    world.quota = False
    result = await _call(email_tasks.send_reply, str(world.rs.id), "Ответ")
    assert result == {"status": "error", "reason": "subscription_limit"}
    assert FakeSMTP.sent == []
    assert world.created == []


@pytest.mark.asyncio
async def test_unknown_supplier_row(world):
    result = await _call(email_tasks.send_custom_email, str(uuid4()), "S", "B")
    assert result == {"status": "error", "reason": "rs_not_found"}

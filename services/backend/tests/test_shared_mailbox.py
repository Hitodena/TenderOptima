"""A new user gets the shared TenderOptima mailbox; problems never block."""

import uuid
from types import SimpleNamespace

import pytest

from backend.api.auth import router as auth_router


def _config(default=None, system=None):
    return SimpleNamespace(
        default_user_mail_account_id=default, system_mail_account_id=system
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("default", "system", "expected"),
    [
        ("d", "s", "d"),  # the dedicated shared mailbox first
        (None, "s", "s"),  # else the system mailbox
    ],
)
async def test_the_shared_mailbox_is_assigned(
    monkeypatch, default, system, expected
) -> None:
    ids = {"d": uuid.uuid4(), "s": uuid.uuid4()}
    calls = []

    async def assign(session, *, user_id, account_id):
        calls.append(account_id)

    monkeypatch.setattr(
        auth_router,
        "get_config",
        lambda: _config(
            ids.get(default) if default else None,
            ids.get(system) if system else None,
        ),
    )
    monkeypatch.setattr(
        auth_router.MailAccountDAO, "assign_admin_account", assign
    )
    await auth_router._assign_shared_mailbox(None, uuid.uuid4())
    assert calls == [ids[expected]]


@pytest.mark.asyncio
async def test_nothing_configured_nothing_assigned(monkeypatch) -> None:
    called = False

    async def assign(*_a, **_k):
        nonlocal called
        called = True

    monkeypatch.setattr(auth_router, "get_config", lambda: _config())
    monkeypatch.setattr(
        auth_router.MailAccountDAO, "assign_admin_account", assign
    )
    await auth_router._assign_shared_mailbox(None, uuid.uuid4())
    assert not called


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [
        LookupError("mail_account_not_found"),
        PermissionError("custom_account_assignment_forbidden"),
    ],
)
async def test_a_wrong_mailbox_never_breaks_registration(
    monkeypatch, error
) -> None:
    async def assign(*_a, **_k):
        raise error

    monkeypatch.setattr(
        auth_router, "get_config", lambda: _config(system=uuid.uuid4())
    )
    monkeypatch.setattr(
        auth_router.MailAccountDAO, "assign_admin_account", assign
    )
    await auth_router._assign_shared_mailbox(None, uuid.uuid4())

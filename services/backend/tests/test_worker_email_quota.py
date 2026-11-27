"""Celery-side outbound email quota check."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from backend.utils.subscription_usage import worker_can_send_emails


def _session_returning(subscription) -> MagicMock:
    result = MagicMock()
    result.scalar_one_or_none.return_value = subscription
    session = MagicMock()
    session.execute = AsyncMock(return_value=result)
    return session


@pytest.mark.asyncio
async def test_nothing_to_send_is_always_allowed():
    session = MagicMock()
    user = SimpleNamespace(id=uuid4())
    assert await worker_can_send_emails(session, user, count=0) is True
    session.execute.assert_not_called()


@pytest.mark.asyncio
async def test_user_without_subscription_cannot_send():
    session = _session_returning(None)
    user = SimpleNamespace(id=uuid4())
    assert await worker_can_send_emails(session, user, count=1) is False

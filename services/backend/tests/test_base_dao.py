"""BaseDAO: rollback on failure, no-op edge cases."""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from backend.db.dao import UserDAO


class BoomError(Exception):
    pass


def _session(*, get_result=None, flush_error=None) -> MagicMock:
    session = MagicMock()
    session.add = MagicMock()
    session.flush = AsyncMock(side_effect=flush_error)
    session.refresh = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.delete = AsyncMock()
    session.get = AsyncMock(return_value=get_result)
    return session


@pytest.mark.asyncio
async def test_create_rolls_back_and_reraises():
    session = _session(flush_error=BoomError())
    with pytest.raises(BoomError):
        await UserDAO.create(session, email="a@b.c")
    session.rollback.assert_awaited_once()
    session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_update_fields_with_no_values_returns_row():
    row = object()
    session = _session(get_result=row)
    assert await UserDAO.update_fields(session, uuid4()) is row
    session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_delete_missing_row_returns_false():
    session = _session(get_result=None)
    assert await UserDAO.delete(session, uuid4()) is False
    session.delete.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_by_id_failure_rolls_back():
    session = _session()
    session.get = AsyncMock(side_effect=BoomError())
    with pytest.raises(BoomError):
        await UserDAO.get_by_id(session, uuid4())
    session.rollback.assert_awaited_once()

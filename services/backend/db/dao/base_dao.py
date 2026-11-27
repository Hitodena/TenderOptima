import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from loguru import logger
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from backend.db.models.base import Base


@asynccontextmanager
async def _rollback_on_error(
    session: AsyncSession, model: type[Base], action: str
) -> AsyncIterator[None]:
    # Callers may catch the error and keep using the session, so roll back
    # here instead of relying on DatabaseSessionManager.session().
    try:
        yield
    except Exception:
        await session.rollback()
        logger.exception(
            "DAO operation failed", action=action, model=model.__name__
        )
        raise


class BaseDAO[T: Base]:
    model: type[T]

    @classmethod
    async def get_by_id(
        cls, session: AsyncSession, id: uuid.UUID | str | int
    ) -> T | None:
        """Load a single row by primary key."""
        async with _rollback_on_error(session, cls.model, "get_by_id"):
            return await session.get(cls.model, id)

    @classmethod
    async def create(cls, session: AsyncSession, **values: Any) -> T:
        new_instance = cls.model(**values)
        async with _rollback_on_error(session, cls.model, "create"):
            session.add(new_instance)
            await session.flush()
            await session.refresh(new_instance)
            await session.commit()
            return new_instance

    @classmethod
    async def get_all(
        cls,
        session: AsyncSession,
        *,
        order_by: ColumnElement | None = None,
        **kwargs: Any,
    ) -> list[T]:
        """Load all rows matching ``kwargs``."""
        stmt = select(cls.model).filter_by(**kwargs)
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        async with _rollback_on_error(session, cls.model, "get_all"):
            return list((await session.execute(stmt)).scalars().all())

    @classmethod
    async def get_page(
        cls,
        session: AsyncSession,
        *,
        page: int = 1,
        size: int = 20,
        order_by: ColumnElement | None = None,
        **kwargs: Any,
    ) -> list[T]:
        """Load one page (1-based) of rows matching ``kwargs``."""
        stmt = select(cls.model).filter_by(**kwargs)
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        stmt = stmt.offset(max(page - 1, 0) * size).limit(size)
        async with _rollback_on_error(session, cls.model, "get_page"):
            return list((await session.execute(stmt)).scalars().all())

    @classmethod
    async def update_fields(
        cls,
        session: AsyncSession,
        id: uuid.UUID | str | int,
        **values: Any,
    ) -> T | None:
        """Update fields of a single row; None when the row is gone."""
        if not values:
            return await cls.get_by_id(session, id)
        stmt = update(cls.model).where(cls.model.id == id).values(**values)  # type: ignore
        async with _rollback_on_error(session, cls.model, "update_fields"):
            await session.execute(stmt)
            await session.flush()
            await session.commit()
            # Core UPDATE bypasses the identity map; with expire_on_commit=False
            # a cached instance would otherwise keep stale attribute values.
            # Refresh only this row — expire_all() also expires other loaded
            # objects (e.g. current_user) and can raise MissingGreenlet later.
            updated = await session.get(cls.model, id)
            if updated is not None:
                await session.refresh(updated)
            return updated

    @classmethod
    async def delete(
        cls, session: AsyncSession, id: uuid.UUID | str | int
    ) -> bool:
        """Delete a single row; False when it does not exist."""
        async with _rollback_on_error(session, cls.model, "delete"):
            instance = await session.get(cls.model, id)
            if not instance:
                return False
            await session.delete(instance)
            await session.flush()
            await session.commit()
            return True

import uuid
from datetime import UTC, datetime, timedelta

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.dao.base_dao import BaseDAO
from backend.db.models import User

_LAST_LOGIN_TOUCH_INTERVAL = timedelta(minutes=15)


class UserDAO(BaseDAO[User]):
    model = User

    @classmethod
    async def get_by_email(
        cls, session: AsyncSession, email: str
    ) -> User | None:
        """Load a user by unique email address."""
        logger.debug("Getting user by email", model=cls.model, email=email)
        try:
            stmt = select(cls.model).where(cls.model.email == email)
            result = await session.execute(stmt)
            instance = result.scalar_one_or_none()
            if instance:
                logger.info(
                    "Got user",
                    instance=instance,
                    model=cls.model,
                    email=email,
                )
            else:
                logger.info(
                    "User not found",
                    model=cls.model,
                    email=email,
                )
            return instance
        except Exception as exc:
            await session.rollback()
            logger.exception(
                "Failed to get user by email",
                error=str(exc),
                model=cls.model,
                email=email,
            )
            raise

    @classmethod
    async def get_by_phone(
        cls, session: AsyncSession, phone: str
    ) -> User | None:
        """Load a user by unique phone number."""
        logger.debug("Getting user by phone", model=cls.model, phone=phone)
        try:
            stmt = select(cls.model).where(cls.model.phone == phone)
            result = await session.execute(stmt)
            instance = result.scalar_one_or_none()
            if instance:
                logger.info(
                    "Got user",
                    instance=instance,
                    model=cls.model,
                    phone=phone,
                )
            else:
                logger.info(
                    "User not found",
                    model=cls.model,
                    phone=phone,
                )
            return instance
        except Exception as exc:
            await session.rollback()
            logger.exception(
                "Failed to get user by phone",
                error=str(exc),
                model=cls.model,
                phone=phone,
            )
            raise

    @classmethod
    async def touch_last_login_if_stale(
        cls,
        session: AsyncSession,
        user: User,
        *,
        min_interval: timedelta = _LAST_LOGIN_TOUCH_INTERVAL,
    ) -> bool:
        """
        Refresh last_login_at when missing or older than ``min_interval``.

        Returns True when the field was updated (and committed).
        """
        now = datetime.now(UTC)
        last = user.last_login_at
        if last is not None:
            if last.tzinfo is None:
                last = last.replace(tzinfo=UTC)
            if now - last < min_interval:
                return False
        user.last_login_at = now
        session.add(user)
        await session.commit()
        await session.refresh(user)
        logger.debug(
            "Touched user last_login_at",
            user_id=str(user.id),
            last_login_at=now.isoformat(),
        )
        return True

    @classmethod
    async def update_contact_info(
        cls,
        session: AsyncSession,
        user_id: uuid.UUID,
        full_name: str | None = None,
        company_name: str | None = None,
        contact_email: str | None = None,
        business_info: str | None = None,
        reminder_text: str | None = None,
        reset_reminder_text: bool = False,
    ) -> User:
        """Update user contact info when it belongs to the given user.

        ``reminder_text`` saves the buyer's own reminder text;
        ``reset_reminder_text`` clears it back to the default.
        """
        logger.debug(
            "Updating user contact info",
            model=cls.model,
            user_id=user_id,
            full_name=full_name,
            company_name=company_name,
            contact_email=contact_email,
            business_info=business_info,
        )
        try:
            user = await cls.get_by_id(session, user_id)
            if user is None:
                raise ValueError(f"User with id {user_id} not found")
            if full_name is not None:
                user.full_name = full_name
            if company_name is not None:
                user.company_name = company_name
            if contact_email is not None:
                user.contact_email = contact_email
            if business_info is not None:
                user.business_info = business_info
            if reset_reminder_text:
                user.reminder_text = None
            elif reminder_text is not None:
                user.reminder_text = reminder_text
            session.add(user)
            await session.flush()
            await session.refresh(user)
            await session.commit()
            logger.info(
                "User contact info updated", model=cls.model, user_id=user_id
            )
            return user
        except Exception as exc:
            await session.rollback()
            logger.exception(
                "Failed to update user contact info",
                error=str(exc),
                model=cls.model,
                user_id=user_id,
            )
            raise

    @classmethod
    async def revoke_required_consent(
        cls,
        session: AsyncSession,
        user_id: uuid.UUID,
        *,
        reason: str | None = None,
    ) -> User:
        """Record required consent withdrawal and disable account access."""
        user = await cls.get_by_id(session, user_id)
        if user is None:
            raise ValueError(f"User with id {user_id} not found")

        now = datetime.now(UTC)
        user.agree_terms = False
        user.consent_revoked_at = user.consent_revoked_at or now
        if reason and not user.deleted_reason:
            user.deleted_reason = reason

        session.add(user)
        await session.flush()
        await session.refresh(user)
        await session.commit()
        logger.info("User consent revoked", user_id=user_id)
        return user

    @classmethod
    async def anonymize_account(
        cls,
        session: AsyncSession,
        user_id: uuid.UUID,
        *,
        hashed_password: str,
        reason: str | None = None,
    ) -> User:
        """Soft-delete a user while preserving related business records."""
        user = await cls.get_by_id(session, user_id)
        if user is None:
            raise ValueError(f"User with id {user_id} not found")

        now = datetime.now(UTC)
        deleted_email = f"deleted-{user.id}@deleted.tenderoptima.local"
        user.email = deleted_email
        user.hashed_password = hashed_password
        user.full_name = "Удалённый пользователь"
        user.company_name = None
        user.phone = None
        user.contact_email = None
        user.business_info = None
        user.mail_account_id = None
        user.agree_terms = False
        user.agree_marketing = False
        user.consent_revoked_at = user.consent_revoked_at or now
        user.deleted_at = user.deleted_at or now
        user.deleted_reason = reason

        session.add(user)
        await session.flush()
        await session.refresh(user)
        await session.commit()
        logger.info("User account anonymized", user_id=user_id)
        return user

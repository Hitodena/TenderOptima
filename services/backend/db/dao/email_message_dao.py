import uuid
from datetime import UTC, datetime

from loguru import logger
from sqlalchemy import case, cast, func, or_, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.db.dao.base_dao import BaseDAO
from backend.db.models import (
    EmailMessage,
    Request,
    RequestSupplier,
    ResponseAnalysis,
    Supplier,
    User,
)
from backend.enums import EmailMessageDirection, TZAnalysisRunStatus
from backend.schemas.thread import ThreadSummaryRow, is_thread_unread
from backend.utils.email_content import NOT_DIALOGUE_KINDS, MessageKind

_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


class EmailMessageDAO(BaseDAO[EmailMessage]):
    model = EmailMessage

    @classmethod
    async def get_by_request(
        cls, session: AsyncSession, request_id: uuid.UUID
    ) -> list[EmailMessage]:
        """Load all email messages for a request."""
        logger.debug(
            "Getting email messages by request",
            model=cls.model,
            request_id=request_id,
        )
        try:
            stmt = (
                select(cls.model)
                .join(cls.model.request_supplier)
                .where(
                    RequestSupplier.request_id == request_id,
                    cls.model.direction
                    == EmailMessageDirection.INCOMING.value,
                )
                .options(
                    selectinload(cls.model.request_supplier).selectinload(
                        RequestSupplier.supplier
                    )
                )
                .order_by(EmailMessage.received_at.desc())
            )
            result = await session.execute(stmt)
            messages = list(result.scalars().all())
            logger.info(
                "Got email messages by request",
                model=cls.model.__name__,
                count=len(messages),
                request_id=request_id,
            )
            return messages
        except Exception as exc:
            await session.rollback()
            logger.exception(
                "Failed to get email messages by request",
                error=str(exc),
                model=cls.model,
                request_id=request_id,
            )
            raise

    @classmethod
    async def get_thread_by_request_supplier_id(
        cls,
        session: AsyncSession,
        request_supplier_id: uuid.UUID,
        *,
        dialogue_only: bool = False,
        with_analysis: bool = False,
    ) -> list[EmailMessage]:
        """Return all messages for a request-supplier link, oldest first.

        dialogue_only drops forwards to colleagues and their answers: they must
        not set the
        subject or the In-Reply-To of the next letter to the supplier.
        """
        logger.debug(
            "Getting email messages by request-supplier id",
            model=cls.model,
            request_supplier_id=request_supplier_id,
        )
        stmt = (
            select(cls.model)
            .where(
                cls.model.request_supplier_id == request_supplier_id,
            )
            .order_by(cls.model.received_at.asc())
        )
        if dialogue_only:
            stmt = stmt.where(
                or_(
                    cls.model.kind.is_(None),
                    cls.model.kind.not_in(NOT_DIALOGUE_KINDS),
                )
            )
        if with_analysis:
            stmt = stmt.options(selectinload(cls.model.analysis))
        result = await session.execute(stmt)
        messages = list(result.scalars().all())
        logger.info(
            "Got email messages by request-supplier id",
            model=cls.model.__name__,
            count=len(messages),
            request_supplier_id=request_supplier_id,
        )
        return messages

    @classmethod
    async def get_latest_incoming_by_request_supplier_id(
        cls, session: AsyncSession, request_supplier_id: uuid.UUID
    ) -> EmailMessage | None:
        """Return the most recent incoming message for a request-supplier link."""
        logger.debug(
            "Getting latest incoming message by request-supplier id",
            model=cls.model,
            request_supplier_id=request_supplier_id,
        )
        stmt = (
            select(cls.model)
            .where(
                cls.model.request_supplier_id == request_supplier_id,
                cls.model.direction == EmailMessageDirection.INCOMING.value,
                cls.model.kind.is_(None),
            )
            .order_by(cls.model.received_at.desc())
            .limit(1)
        )
        result = await session.execute(stmt)
        logger.info(
            "Got latest incoming message by request-supplier id",
            model=cls.model.__name__,
            request_supplier_id=request_supplier_id,
        )
        return result.scalar_one_or_none()

    @classmethod
    async def has_supplier_reply(
        cls, session: AsyncSession, request_supplier_id: uuid.UUID
    ) -> bool:
        """True when the supplier wrote at least one ordinary letter."""
        stmt = (
            select(cls.model.id)
            .where(
                cls.model.request_supplier_id == request_supplier_id,
                cls.model.direction == EmailMessageDirection.INCOMING.value,
                cls.model.kind.is_(None),
            )
            .limit(1)
        )
        return (await session.execute(stmt)).first() is not None

    @classmethod
    async def get_incoming_before(
        cls,
        session: AsyncSession,
        request_supplier_id: uuid.UUID,
        before_dt,
        exclude_id: uuid.UUID | None = None,
    ) -> list[EmailMessage]:
        """Incoming messages before *before_dt*, oldest first, with analysis."""
        stmt = (
            select(cls.model)
            .where(
                cls.model.request_supplier_id == request_supplier_id,
                cls.model.direction == EmailMessageDirection.INCOMING.value,
                cls.model.kind.is_(None),
            )
            .options(selectinload(cls.model.analysis))
            .order_by(cls.model.received_at.asc().nulls_last())
        )
        if before_dt is not None:
            stmt = stmt.where(cls.model.received_at < before_dt)
        if exclude_id is not None:
            stmt = stmt.where(cls.model.id != exclude_id)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @classmethod
    async def get_incoming_with_analysis_by_request_supplier_id(
        cls,
        session: AsyncSession,
        request_supplier_id: uuid.UUID,
    ) -> list[EmailMessage]:
        """Supplier letters, newest first, with analysis.

        Robot letters are left out: an old delivery report that was analysed
        before kind existed must not hide the supplier's real offer.
        """
        stmt = (
            select(cls.model)
            .where(
                cls.model.request_supplier_id == request_supplier_id,
                cls.model.direction == EmailMessageDirection.INCOMING.value,
                cls.model.kind.is_(None),
            )
            .options(selectinload(cls.model.analysis))
            .order_by(cls.model.received_at.desc().nulls_last())
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @classmethod
    async def get_by_imap_id(
        cls, session: AsyncSession, imap_id: str
    ) -> EmailMessage | None:
        """Load an email message by mailbox-scoped polling id (host:user:uid)."""
        logger.debug(
            "Getting email message by IMAP ID",
            model=cls.model,
            imap_id=imap_id,
        )
        stmt = select(cls.model).where(cls.model.imap_id == imap_id)
        result = await session.execute(stmt)
        logger.info(
            "Got email message by IMAP ID",
            model=cls.model.__name__,
            imap_id=imap_id,
        )
        return result.scalar_one_or_none()

    @classmethod
    async def get_by_message_id(
        cls, session: AsyncSession, message_id: str
    ) -> EmailMessage | None:
        """Load message by RFC Message-ID header."""
        stmt = (
            select(cls.model)
            .where(cls.model.message_id == message_id)
            .options(
                selectinload(cls.model.request_supplier).selectinload(
                    RequestSupplier.request
                )
            )
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    @classmethod
    async def list_admin_analysis_page(
        cls,
        session: AsyncSession,
        *,
        page: int = 1,
        size: int = 20,
        q: str | None = None,
        with_attachments_only: bool = False,
    ) -> tuple[list[EmailMessage], int]:
        """Paginated incoming messages that have a response analysis."""
        from backend.db.models.response import ResponseAnalysis

        offset = max(page - 1, 0) * size
        filters = [
            cls.model.direction == EmailMessageDirection.INCOMING.value,
            ResponseAnalysis.id.is_not(None),
        ]
        if with_attachments_only:
            # Exclude NULL, non-arrays, and empty arrays.
            # jsonb_array_length() errors on non-arrays, so guard with CASE.
            attachments_jsonb = cast(cls.model.attachments, JSONB)
            filters.append(
                case(
                    (cls.model.attachments.is_(None), False),
                    (
                        func.jsonb_typeof(attachments_jsonb) != "array",
                        False,
                    ),
                    else_=func.jsonb_array_length(attachments_jsonb) > 0,
                )
            )
        if q and q.strip():
            needle = f"%{q.strip()}%"
            filters.append(
                or_(
                    cls.model.subject.ilike(needle),
                    cls.model.from_email.ilike(needle),
                    Request.query.ilike(needle),
                    User.email.ilike(needle),
                    Supplier.company_name.ilike(needle),
                    Supplier.main_email.ilike(needle),
                )
            )

        base = (
            select(cls.model.id)
            .join(cls.model.analysis)
            .join(cls.model.request_supplier)
            .join(RequestSupplier.request)
            .outerjoin(Request.user)
            .outerjoin(RequestSupplier.supplier)
            .where(*filters)
        )
        total = int(
            (
                await session.execute(
                    select(func.count()).select_from(base.subquery())
                )
            ).scalar_one()
        )
        id_stmt = (
            base.order_by(cls.model.received_at.desc().nulls_last())
            .offset(offset)
            .limit(size)
        )
        ids = list((await session.execute(id_stmt)).scalars().all())
        if not ids:
            return [], total

        stmt = (
            select(cls.model)
            .where(cls.model.id.in_(ids))
            .options(
                selectinload(cls.model.analysis),
                selectinload(cls.model.request_supplier).selectinload(
                    RequestSupplier.supplier
                ),
                selectinload(cls.model.request_supplier)
                .selectinload(RequestSupplier.request)
                .selectinload(Request.user),
            )
            .order_by(cls.model.received_at.desc().nulls_last())
        )
        rows = list((await session.execute(stmt)).unique().scalars().all())
        return rows, total

    @classmethod
    async def get_admin_analysis_detail(
        cls,
        session: AsyncSession,
        message_id: uuid.UUID,
    ) -> EmailMessage | None:
        """Load one message with analysis and supplier/request context."""
        stmt = (
            select(cls.model)
            .where(cls.model.id == message_id)
            .options(
                selectinload(cls.model.analysis),
                selectinload(cls.model.request_supplier).selectinload(
                    RequestSupplier.supplier
                ),
                selectinload(cls.model.request_supplier)
                .selectinload(RequestSupplier.request)
                .selectinload(Request.user),
            )
        )
        return (await session.execute(stmt)).scalar_one_or_none()

    @classmethod
    async def list_admin_page(
        cls,
        session: AsyncSession,
        *,
        page: int = 1,
        size: int = 20,
        missing_subject_only: bool = False,
    ) -> tuple[list[EmailMessage], int]:
        """Paginated email messages for admin routing UI."""
        offset = max(page - 1, 0) * size
        filters = []
        if missing_subject_only:
            filters.append(
                cls.model.direction == EmailMessageDirection.INCOMING.value,
            )
            filters.append(
                or_(
                    cls.model.subject.is_(None),
                    func.trim(cls.model.subject) == "",
                )
            )
        total_stmt = select(func.count()).select_from(cls.model)
        if filters:
            total_stmt = total_stmt.where(*filters)
        total = int((await session.execute(total_stmt)).scalar_one())
        stmt = (
            select(cls.model)
            .options(
                selectinload(cls.model.request_supplier).selectinload(
                    RequestSupplier.supplier
                ),
                selectinload(cls.model.request_supplier)
                .selectinload(RequestSupplier.request)
                .selectinload(Request.user),
            )
            .order_by(cls.model.received_at.desc().nulls_last())
            .offset(offset)
            .limit(size)
        )
        if filters:
            stmt = stmt.where(*filters)
        rows = list((await session.execute(stmt)).unique().scalars().all())
        return rows, total

    @classmethod
    async def _count_messages_by_request_supplier(
        cls,
        session: AsyncSession,
        request_id: uuid.UUID,
    ) -> dict[uuid.UUID, int]:
        """Incoming count per request_supplier_id for enabled links."""
        stmt = (
            select(
                cls.model.request_supplier_id,
                func.count().label("message_count"),
            )
            .join(RequestSupplier)
            .where(
                RequestSupplier.request_id == request_id,
                RequestSupplier.is_enabled.is_(True),
                cls.model.direction == EmailMessageDirection.INCOMING.value,
                # supplier letters only: no delivery reports or auto replies
                cls.model.kind.is_(None),
            )
            .group_by(cls.model.request_supplier_id)
        )
        rows = (await session.execute(stmt)).all()
        return {row[0]: int(row[1]) for row in rows}

    @classmethod
    async def _latest_colleague_replies(
        cls,
        session: AsyncSession,
        request_id: uuid.UUID,
    ) -> dict[uuid.UUID, EmailMessage]:
        """Newest colleague reply per request-supplier (for «new» only)."""
        stmt = (
            select(cls.model)
            .join(RequestSupplier)
            .where(
                RequestSupplier.request_id == request_id,
                RequestSupplier.is_enabled.is_(True),
                cls.model.direction == EmailMessageDirection.INCOMING.value,
                cls.model.kind == MessageKind.COLLEAGUE_REPLY.value,
            )
            .distinct(cls.model.request_supplier_id)
            .order_by(
                cls.model.request_supplier_id,
                cls.model.received_at.desc().nulls_last(),
            )
        )
        rows = (await session.execute(stmt)).scalars().all()
        return {
            m.request_supplier_id: m for m in rows if m.request_supplier_id
        }

    @classmethod
    async def _outgoing_rs_ids_by_request(
        cls,
        session: AsyncSession,
        request_id: uuid.UUID,
    ) -> set[uuid.UUID]:
        """Request-supplier ids that have at least one outgoing message."""
        stmt = (
            select(cls.model.request_supplier_id)
            .join(RequestSupplier)
            .where(
                RequestSupplier.request_id == request_id,
                RequestSupplier.is_enabled.is_(True),
                cls.model.direction == EmailMessageDirection.OUTGOING.value,
            )
            .distinct()
        )
        rows = (await session.execute(stmt)).all()
        return {row[0] for row in rows if row[0] is not None}

    @classmethod
    async def _latest_message_per_request_supplier(
        cls,
        session: AsyncSession,
        request_id: uuid.UUID,
        *,
        incoming_only: bool = False,
    ) -> list[EmailMessage]:
        """One latest message per enabled request-supplier (any or incoming)."""
        conditions = [
            RequestSupplier.request_id == request_id,
            RequestSupplier.is_enabled.is_(True),
            # a forward to a colleague is not part of the supplier dialogue
            or_(
                cls.model.kind.is_(None),
                cls.model.kind.not_in(NOT_DIALOGUE_KINDS),
            ),
        ]
        if incoming_only:
            conditions.append(
                cls.model.direction == EmailMessageDirection.INCOMING.value,
            )
        stmt = (
            select(cls.model)
            .join(cls.model.request_supplier)
            .where(*conditions)
            .distinct(cls.model.request_supplier_id)
            .order_by(
                cls.model.request_supplier_id,
                cls.model.received_at.desc().nulls_last(),
            )
            .options(
                selectinload(cls.model.request_supplier).selectinload(
                    RequestSupplier.supplier
                )
            )
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @classmethod
    async def get_threads_summary(
        cls, session: AsyncSession, request_id: uuid.UUID
    ) -> list[ThreadSummaryRow]:
        """Enabled request-suppliers with >=1 message (incoming or outgoing)."""
        logger.debug(
            "Getting thread summaries by request",
            model=cls.model,
            request_id=request_id,
        )
        try:
            incoming_counts = await cls._count_messages_by_request_supplier(
                session, request_id
            )
            outgoing_ids = await cls._outgoing_rs_ids_by_request(
                session, request_id
            )
            latest_any = await cls._latest_message_per_request_supplier(
                session, request_id, incoming_only=False
            )
            if not latest_any:
                return []

            latest_incoming = await cls._latest_message_per_request_supplier(
                session, request_id, incoming_only=True
            )
            incoming_by_rs = {
                message.request_supplier_id: message
                for message in latest_incoming
                if message.request_supplier_id is not None
            }
            # a colleague's answer to a forward is new mail for the buyer too
            colleague_by_rs = await cls._latest_colleague_replies(
                session, request_id
            )

            summaries: list[ThreadSummaryRow] = []
            for message in latest_any:
                rs_id = message.request_supplier_id
                if rs_id is None:
                    continue
                rs = message.request_supplier
                if rs is None:
                    continue
                incoming_msg = incoming_by_rs.get(rs_id)
                unread = any(
                    is_thread_unread(msg, rs.thread_read_at)
                    for msg in (incoming_msg, colleague_by_rs.get(rs_id))
                    if msg is not None
                )
                try:
                    summaries.append(
                        ThreadSummaryRow.from_message(
                            message,
                            incoming_counts.get(rs_id, 0),
                            has_outgoing=rs_id in outgoing_ids,
                            unread=unread,
                            latest_incoming=incoming_msg,
                        )
                    )
                except ValueError:
                    logger.warning(
                        "Skipping thread row with missing relations",
                        request_supplier_id=str(rs_id),
                    )
                    continue

            # Threads with incoming replies first, then by latest activity desc.
            summaries.sort(
                key=lambda row: (
                    row.message_count > 0,
                    row.last_message.received_at.timestamp()
                    if row.last_message.received_at
                    else 0.0,
                ),
                reverse=True,
            )
            logger.info(
                "Got thread summaries by request",
                model=cls.model.__name__,
                count=len(summaries),
                request_id=request_id,
            )
            return summaries
        except Exception as exc:
            await session.rollback()
            logger.exception(
                "Failed to get thread summaries by request",
                error=str(exc),
                model=cls.model,
                request_id=request_id,
            )
            raise

    @classmethod
    async def get_stage_flags_for_requests(
        cls,
        session: AsyncSession,
        request_ids: list[uuid.UUID],
    ) -> tuple[set[uuid.UUID], set[uuid.UUID]]:
        """Requests with an analysed answer, and requests with a winner."""
        if not request_ids:
            return set(), set()
        analysed_stmt = (
            select(RequestSupplier.request_id)
            .select_from(ResponseAnalysis)
            .join(cls.model, ResponseAnalysis.response_id == cls.model.id)
            .join(
                RequestSupplier,
                cls.model.request_supplier_id == RequestSupplier.id,
            )
            .where(
                RequestSupplier.request_id.in_(request_ids),
                ResponseAnalysis.status == TZAnalysisRunStatus.ACTIVE.value,
            )
            .distinct()
        )
        winner_stmt = (
            select(RequestSupplier.request_id)
            .where(
                RequestSupplier.request_id.in_(request_ids),
                RequestSupplier.is_winner.is_(True),
            )
            .distinct()
        )
        analysed = set((await session.execute(analysed_stmt)).scalars().all())
        winners = set((await session.execute(winner_stmt)).scalars().all())
        return analysed, winners

    @classmethod
    async def get_message_stats_for_requests(
        cls,
        session: AsyncSession,
        request_ids: list[uuid.UUID],
    ) -> dict[uuid.UUID, tuple[int, int, int, int, int]]:
        """Return (total, incoming, unread_threads, incoming_suppliers, sent).

        unread_threads = supplier links whose latest incoming message is newer
        than thread_read_at (or never marked read).
        sent = request letters that went out to suppliers (one per supplier).
        """
        if not request_ids:
            return {}

        totals: dict[uuid.UUID, int] = dict.fromkeys(request_ids, 0)
        incoming: dict[uuid.UUID, int] = dict.fromkeys(request_ids, 0)
        unread: dict[uuid.UUID, int] = dict.fromkeys(request_ids, 0)
        incoming_suppliers: dict[uuid.UUID, int] = dict.fromkeys(
            request_ids, 0
        )
        sent: dict[uuid.UUID, int] = dict.fromkeys(request_ids, 0)

        def _count_stmt(*, incoming_only: bool = False):
            stmt = (
                select(
                    RequestSupplier.request_id,
                    func.count(cls.model.id).label("message_count"),
                )
                .select_from(cls.model)
                .join(
                    RequestSupplier,
                    cls.model.request_supplier_id == RequestSupplier.id,
                )
                .where(RequestSupplier.request_id.in_(request_ids))
                .group_by(RequestSupplier.request_id)
            )
            if incoming_only:
                stmt = stmt.where(
                    cls.model.direction == EmailMessageDirection.INCOMING.value
                )
            return stmt

        for request_id, count in await session.execute(_count_stmt()):
            totals[request_id] = int(count)

        for request_id, count in await session.execute(
            _count_stmt(incoming_only=True)
        ):
            incoming[request_id] = int(count)

        incoming_suppliers_stmt = (
            select(
                RequestSupplier.request_id,
                func.count(func.distinct(cls.model.request_supplier_id)).label(
                    "supplier_count"
                ),
            )
            .select_from(cls.model)
            .join(
                RequestSupplier,
                cls.model.request_supplier_id == RequestSupplier.id,
            )
            .where(
                RequestSupplier.request_id.in_(request_ids),
                cls.model.direction == EmailMessageDirection.INCOMING.value,
            )
            .group_by(RequestSupplier.request_id)
        )
        for request_id, count in await session.execute(
            incoming_suppliers_stmt
        ):
            incoming_suppliers[request_id] = int(count)

        sent_stmt = (
            select(
                RequestSupplier.request_id,
                func.count(RequestSupplier.id).label("sent_count"),
            )
            .where(
                RequestSupplier.request_id.in_(request_ids),
                RequestSupplier.sent_at.is_not(None),
            )
            .group_by(RequestSupplier.request_id)
        )
        for request_id, count in await session.execute(sent_stmt):
            sent[request_id] = int(count)

        latest_messages = await cls._latest_messages_for_requests(
            session, request_ids
        )
        for message in latest_messages:
            rs = message.request_supplier
            if rs is None:
                continue
            if is_thread_unread(message, rs.thread_read_at):
                unread[rs.request_id] = unread.get(rs.request_id, 0) + 1

        return {
            req_id: (
                totals.get(req_id, 0),
                incoming.get(req_id, 0),
                unread.get(req_id, 0),
                incoming_suppliers.get(req_id, 0),
                sent.get(req_id, 0),
            )
            for req_id in request_ids
        }

    @classmethod
    async def _latest_messages_for_requests(
        cls,
        session: AsyncSession,
        request_ids: list[uuid.UUID],
    ) -> list[EmailMessage]:
        """Latest incoming message per request-supplier for the given requests."""
        return await cls._latest_incoming(session, request_ids)

    @classmethod
    async def get_last_replies_for_requests(
        cls,
        session: AsyncSession,
        request_ids: list[uuid.UUID],
    ) -> dict[uuid.UUID, EmailMessage]:
        """The newest supplier letter of each request (for the list row)."""
        latest: dict[uuid.UUID, EmailMessage] = {}
        for message in await cls._latest_incoming(session, request_ids):
            rs = message.request_supplier
            if rs is None:
                continue
            current = latest.get(rs.request_id)
            if current is None or (message.received_at or _EPOCH) > (
                current.received_at or _EPOCH
            ):
                latest[rs.request_id] = message
        return latest

    @classmethod
    async def _latest_incoming(
        cls,
        session: AsyncSession,
        request_ids: list[uuid.UUID],
    ) -> list[EmailMessage]:
        stmt = (
            select(cls.model)
            .join(
                RequestSupplier,
                cls.model.request_supplier_id == RequestSupplier.id,
            )
            .where(
                RequestSupplier.request_id.in_(request_ids),
                cls.model.direction == EmailMessageDirection.INCOMING.value,
            )
            .distinct(cls.model.request_supplier_id)
            .order_by(
                cls.model.request_supplier_id,
                cls.model.received_at.desc().nulls_last(),
            )
            .options(selectinload(cls.model.request_supplier))
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())

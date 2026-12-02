import mimetypes
import uuid
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Annotated
from urllib.parse import unquote

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import (
    get_config_instance,
    get_current_user,
    get_request_or_404,
    get_session,
)
from backend.api.subscriptions.enforcement import (
    ensure_can_search,
    ensure_can_send_emails,
    ensure_module_1_access,
)
from backend.api.user_requests.schemas import (
    Attachment,
    ImportedPositionResponse,
    LaunchMailingResponse,
    PositionsImportResponse,
    ReminderStateResponse,
    RequestCloseResponse,
    RequestCreate,
    RequestEmailUpdate,
    RequestFromBookmarksCreate,
    RequestHistoryPageResponse,
    RequestResponse,
    RequestStageUpdate,
    RequestUpdate,
    SearchQueuedResponse,
)
from backend.celery_app.tasks.email_tasks import (
    queue_reminders_for_request,
    send_emails,
    silent_suppliers,
)
from backend.celery_app.tasks.parser_tasks import run_parser_search
from backend.core.config import ALLOWED_CONTENT_TYPES, Config
from backend.db.dao import (
    EmailMessageDAO,
    RequestDAO,
    RequestSupplierDAO,
    SupplierBookmarkListDAO,
)
from backend.db.models import User
from backend.enums import RequestHistoryGroup, RequestStatus
from backend.services.analysis.email_queue import queue_email_analysis
from backend.services.onboarding_demo import create_demo_request
from backend.services.request_from_bookmarks import attach_bookmark_item
from backend.services.request_repeat import repeat_request
from backend.utils import attachment_thumbnail as thumbs
from backend.utils.comparison_price import merge_multi_position_price_params
from backend.utils.email_utils import (
    build_request_email_body,
    refresh_request_email_body,
)
from backend.utils.positions_import import (
    PositionsImportError,
    positions_from_csv,
    positions_from_xlsx,
)
from backend.utils.reminder import (
    REMINDER_AFTER_WORKING_DAYS,
    add_working_days,
)
from backend.utils.request_list import (
    RequestShow,
    RequestSort,
    sort_and_filter,
)
from backend.utils.request_stage import RequestStage, request_stage
from backend.utils.upload_validation import reject_legacy_doc_upload

router = APIRouter(prefix="/requests", tags=["Requests"])


async def _request_responses_with_stats(
    session: AsyncSession,
    requests: list,
    *,
    total_count: int | None = None,
) -> list[RequestResponse]:
    """Attach supplier message aggregates to request list rows."""
    if not requests:
        return []
    ids = [r.id for r in requests]
    stats = await EmailMessageDAO.get_message_stats_for_requests(session, ids)
    last_replies = await EmailMessageDAO.get_last_replies_for_requests(
        session, ids
    )
    analysed, winners = await EmailMessageDAO.get_stage_flags_for_requests(
        session, ids
    )
    empty_stats = (0, 0, 0, 0, 0)
    is_first = total_count == 1
    return [
        RequestResponse.from_model(
            r,
            stage=request_stage(
                r.status,
                letters_sent=stats.get(r.id, empty_stats)[4],
                has_analysed_answer=r.id in analysed,
                has_winner=r.id in winners,
                override=getattr(r, "stage_override", None),
            ).value,
            last_reply=last_replies.get(r.id),
            supplier_messages_total=stats.get(r.id, empty_stats)[0],
            supplier_messages_incoming=stats.get(r.id, empty_stats)[1],
            supplier_messages_unread=stats.get(r.id, empty_stats)[2],
            supplier_messages_incoming_suppliers=stats.get(r.id, empty_stats)[
                3
            ],
            supplier_messages_sent=stats.get(r.id, empty_stats)[4],
            is_first_request=is_first,
        )
        for r in requests
    ]


def _resolve_and_validate_attachment_path(
    raw_path: str, upload_dir: str
) -> Path | None:
    """Sanitize, handle legacy full paths, return safe Path under upload_dir or None."""
    try:
        decoded = unquote(raw_path)
        p = Path(decoded)
        if "uploads" in p.parts:
            idx = p.parts.index("uploads")
            rel = Path(*p.parts[idx + 1 :])
        else:
            rel = p
        base = Path(upload_dir).resolve()
        candidate = (base / rel).resolve(strict=False)
        if not str(candidate).startswith(str(base)):
            return None
        if candidate.is_file():
            return candidate
        return None
    except Exception:
        return None


@router.post(
    "/",
    response_model=RequestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new supplier search request",
)
async def create_request(
    body: RequestCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> RequestResponse:
    """Create a draft request with query and delivery region."""
    await ensure_module_1_access(session, current_user)
    request = await RequestDAO.create(
        session,
        user_id=current_user.id,
        query=body.query,
        delivery_region=body.delivery_region,
        is_multi_position=False,
        status=RequestStatus.DRAFT,
    )
    return RequestResponse.model_validate(request)


@router.post(
    "/from-bookmarks",
    response_model=RequestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a request from a supplier bookmark list",
)
async def create_request_from_bookmarks(
    body: RequestFromBookmarksCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> RequestResponse:
    """Create an active request and attach all suppliers from a bookmark list."""
    await ensure_module_1_access(session, current_user)
    bookmark_list = await SupplierBookmarkListDAO.get_by_id_for_user(
        session, body.bookmark_list_id, current_user.id
    )
    if bookmark_list is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="База поставщиков не найдена",
        )
    if not bookmark_list.items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="В выбранной базе нет поставщиков",
        )

    request = await RequestDAO.create(
        session,
        user_id=current_user.id,
        query=body.query,
        delivery_region=body.delivery_region,
        is_multi_position=False,
        status=RequestStatus.ACTIVE,
    )
    attached = 0
    for item in bookmark_list.items:
        created = await attach_bookmark_item(
            session,
            request_id=request.id,
            user_id=current_user.id,
            item=item,
        )
        if created:
            attached += 1

    if attached == 0:
        await RequestDAO.delete(session, request.id)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Не удалось добавить поставщиков из базы",
        )

    logger.info(
        "Request created from bookmark list",
        request_id=str(request.id),
        bookmark_list_id=str(bookmark_list.id),
        attached=attached,
    )
    return RequestResponse.model_validate(request)


@router.post(
    "/{request_id}/search",
    response_model=SearchQueuedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Queue supplier search task",
)
async def search_suppliers(
    request_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> SearchQueuedResponse:
    """Queue background parser search for an owned request in draft or active status."""
    request = await get_request_or_404(request_id, session, current_user)

    if request.status not in (RequestStatus.DRAFT, RequestStatus.ACTIVE):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot search in status '{request.status}'",
        )

    await ensure_can_search(session, current_user)

    await RequestDAO.update_fields(
        session,
        request_id,
        status=RequestStatus.SEARCHING.value,
        search_error=None,
    )
    run_parser_search.delay(str(request_id))  # type: ignore
    logger.info("parser.search task queued", request_id=str(request_id))
    return SearchQueuedResponse(
        status="search_queued", request_id=str(request_id)
    )


@router.post(
    "/{request_id}/launch",
    response_model=LaunchMailingResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Queue email campaign for a request",
)
async def launch_mailing(
    request_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> LaunchMailingResponse:
    """Queue Celery task to email all pending enabled suppliers for the request."""
    request = await get_request_or_404(request_id, session, current_user)
    if request.is_demo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Это пример запроса: из него письма не отправляются",
        )

    pending_count = await RequestSupplierDAO.count_pending(session, request.id)
    if pending_count == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No pending suppliers. Run /search first.",
        )

    if request.status == RequestStatus.DRAFT:
        await RequestDAO.update_fields(
            session, request_id, status=RequestStatus.ACTIVE.value
        )
        request = await get_request_or_404(request_id, session, current_user)

    if request.status not in (
        RequestStatus.ACTIVE,
        RequestStatus.COMPLETED,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot launch mailing in status '{request.status}'",
        )

    await ensure_can_send_emails(
        session, current_user, pending_count=pending_count
    )

    send_emails.delay(str(request_id))  # type: ignore
    logger.info("send_emails task queued", request_id=str(request_id))

    await RequestDAO.update_fields(
        session, request.id, status=RequestStatus.QUEUED.value
    )

    return LaunchMailingResponse(
        status=RequestStatus.QUEUED,
        request_id=str(request_id),
        pending=pending_count,
    )


@router.get(
    "/",
    response_model=list[RequestResponse],
    summary="List all requests for the current user",
)
async def get_requests(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[RequestResponse]:
    """List all requests owned by the current user, newest first."""
    requests = await RequestDAO.get_all(
        session,
        user_id=current_user.id,
        is_demo=False,
        order_by=RequestDAO.model.created_at.desc(),
    )
    return await _request_responses_with_stats(
        session, requests, total_count=len(requests)
    )


@router.get(
    "/history",
    response_model=RequestHistoryPageResponse,
    summary="Paginated request history by lifecycle group",
)
async def get_request_history(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    group: Annotated[
        RequestHistoryGroup,
        Query(description="History tab: active or closed"),
    ],
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 10,
    q: Annotated[
        str | None,
        Query(
            max_length=200,
            description="Search in query and delivery_region",
        ),
    ] = None,
    sort: Annotated[RequestSort, Query()] = RequestSort.ACTIVITY,
    show: Annotated[RequestShow, Query()] = RequestShow.ALL,
) -> RequestHistoryPageResponse:
    """Return a page of requests for the active or closed history tab.

    group=all: filter and sort over all of the user's requests, then the
    page; ``total`` counts them for numbered pages.
    """
    if group == RequestHistoryGroup.ALL:
        rows, _ = await RequestDAO.get_history_page_by_user(
            session, current_user.id, group, page=1, size=10_000, search=q
        )
        every = await _request_responses_with_stats(session, rows)
        ordered = sort_and_filter(every, show, sort)
        start = (page - 1) * size
        return RequestHistoryPageResponse(
            items=ordered[start : start + size],
            page=page,
            size=size,
            has_more=start + size < len(ordered),
            group=group,
            total=len(ordered),
        )
    rows, has_more = await RequestDAO.get_history_page_by_user(
        session,
        current_user.id,
        group,
        page=page,
        size=size,
        search=q,
    )
    items = await _request_responses_with_stats(session, rows)
    return RequestHistoryPageResponse(
        items=items,
        page=page,
        size=size,
        has_more=has_more,
        group=group,
    )


@router.get(
    "/{request_id}",
    response_model=RequestResponse,
    summary="Retrieve a single request by ID",
)
async def get_request(
    request_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> RequestResponse:
    """Return one request by id if it belongs to the current user."""
    request = await get_request_or_404(request_id, session, current_user)
    all_requests = await RequestDAO.get_all(
        session, user_id=current_user.id, is_demo=False
    )
    rows = await _request_responses_with_stats(
        session, [request], total_count=len(all_requests)
    )
    return rows[0]


@router.post(
    "/{request_id}/demo",
    response_model=RequestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create the onboarding sample request from this request",
)
async def create_demo_from_request(
    request_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> RequestResponse:
    """Sample request with fictional suppliers and their letters.

    The letters are generated; analysis and comparison are the real ones.
    Nothing is sent. One sample per account — repeated calls return it.
    """
    source = await get_request_or_404(request_id, session, current_user)
    if source.is_demo:
        demo = source
        to_analyze: list[uuid.UUID] = []
    else:
        demo, to_analyze = await create_demo_request(
            session, current_user, source
        )
    for message_id in to_analyze:
        await queue_email_analysis(session, message_id, demo, reanalyze=False)
    rows = await _request_responses_with_stats(session, [demo])
    return rows[0]


@router.patch(
    "/{request_id}",
    response_model=RequestResponse,
    summary="Update optional fields and additional parameters for the request email",
)
async def update_request_additional_params(
    request_id: uuid.UUID,
    body: RequestUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> RequestResponse:
    """Update description and additional_params before mailing."""
    existing = await get_request_or_404(request_id, session, current_user)
    is_multi = (
        body.is_multi_position
        if body.is_multi_position is not None
        else bool(existing.is_multi_position)
    )
    additional_params = body.additional_params
    if is_multi:
        additional_params = merge_multi_position_price_params(
            additional_params,
            body.description,
        )
    update_values: dict = {
        "additional_params": additional_params,
        "description": body.description,
    }
    if body.is_multi_position is not None:
        update_values["is_multi_position"] = body.is_multi_position
    await RequestDAO.update_fields(session, request_id, **update_values)
    updated = await RequestDAO.get_by_id(session, request_id)
    return RequestResponse.model_validate(updated)


@router.post(
    "/{request_id}/attachments",
    response_model=list[Attachment],
    summary="Upload attachments for a request",
)
async def upload_attachments(
    request_id: uuid.UUID,
    files: list[UploadFile],
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    config: Annotated[Config, Depends(get_config_instance)],
) -> list[Attachment]:
    """Upload one or more files and append their paths to the request."""
    request = await get_request_or_404(request_id, session, current_user)

    if request.status == RequestStatus.QUEUED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot upload attachments to a queued request",
        )

    if len(files) > config.max_upload_files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum {config.max_upload_files} files allowed per request",
        )

    upload_dir = Path(config.upload_dir)
    try:
        upload_dir.mkdir(parents=True, exist_ok=True)
    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Cannot create upload directory '{upload_dir}'. Check server configuration.",
        ) from exc

    request_upload_dir = upload_dir / str(request_id)
    try:
        request_upload_dir.mkdir(parents=True, exist_ok=True)
    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Cannot create request upload directory '{request_upload_dir}'. Check server configuration.",
        ) from exc

    results: list[Attachment] = []
    existing_paths = request.attachment_paths or []

    for file in files:
        if file.size and file.size > config.max_upload_size:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File {file.filename} exceeds max upload size",
            )

    # the letter carries every file of the request: keep it under the limit
    letter_size = attachments_total_size(existing_paths) + sum(
        file.size or 0 for file in files
    )
    if letter_size > config.max_letter_attachments_size:
        limit_mb = config.max_letter_attachments_size // (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"Вложения письма вместе больше {limit_mb} МБ — "
                "почта поставщика может не принять такое письмо"
            ),
        )

    for file in files:
        if (
            file.content_type
            and file.content_type not in ALLOWED_CONTENT_TYPES
        ):
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"File type {file.content_type} not supported",
            )

        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_417_EXPECTATION_FAILED,
                detail="File name not found",
            )
        reject_legacy_doc_upload(file.filename)

        safe_filename = Path(file.filename).name.replace("..", "_")
        unique_filename = f"{uuid.uuid4().hex}_{safe_filename}"
        file_path = request_upload_dir / unique_filename

        content = await file.read()
        file_path.write_bytes(content)

        attachment_info = Attachment(
            filename=safe_filename,
            content_type=file.content_type,
            size=len(content),
            path=str(file_path),
        )
        results.append(attachment_info)
        existing_paths.append(str(file_path))

    await RequestDAO.update_fields(
        session, request_id, attachment_paths=existing_paths
    )

    logger.info(
        "Attachments uploaded",
        request_id=str(request_id),
        count=len(results),
        user_id=str(current_user.id),
    )

    return results


@router.get(
    "/attachments/serve",
    summary="Download a private attachment",
)
async def serve_attachment(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    config: Annotated[Config, Depends(get_config_instance)],
    attachment_path: str = Query(
        ..., description="Stored attachment path (full or relative)"
    ),
) -> FileResponse:
    """Stream an attachment file after path sanitization and ownership check."""
    candidate = await _owned_attachment(
        attachment_path, session, current_user, config
    )
    filename = candidate.name
    media_type = (
        mimetypes.guess_type(filename)[0] or "application/octet-stream"
    )
    return FileResponse(
        path=str(candidate),
        filename=filename,
        media_type=media_type,
    )


@router.get(
    "/attachments/thumbnail",
    summary="PNG preview of a private attachment (PDF first page or image)",
)
async def attachment_thumbnail(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    config: Annotated[Config, Depends(get_config_instance)],
    attachment_path: Annotated[
        str, Query(description="Stored attachment path (full or relative)")
    ],
    width: Annotated[
        int, Query(ge=thumbs.MIN_WIDTH, le=thumbs.MAX_WIDTH)
    ] = 320,
) -> FileResponse:
    """Same access rules as /attachments/serve; 404 when no preview exists."""
    candidate = await _owned_attachment(
        attachment_path, session, current_user, config
    )
    thumb = await run_in_threadpool(
        thumbs.make_thumbnail,
        candidate,
        Path(config.upload_dir) / thumbs.THUMB_DIR_NAME,
        width,
    )
    if thumb is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No preview for this file",
        )
    return FileResponse(
        path=str(thumb),
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=86400"},
    )


async def _owned_attachment(
    attachment_path: str,
    session: AsyncSession,
    current_user: User,
    config: Config,
) -> Path:
    """Resolve a stored attachment path and check the request belongs to the user."""
    candidate = _resolve_and_validate_attachment_path(
        attachment_path, config.upload_dir
    )
    if candidate is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attachment not found",
        )

    try:
        rel = Path(unquote(attachment_path))
        if "uploads" in rel.parts:
            idx = rel.parts.index("uploads")
            req_part = rel.parts[idx + 1]
        else:
            req_part = rel.parts[0]
        request_id = uuid.UUID(str(req_part))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid attachment path",
        ) from None

    await get_request_or_404(request_id, session, current_user)
    return candidate


@router.patch(
    "/{request_id}/email_message",
    response_model=RequestResponse,
    summary="Update email message for a request",
)
async def update_request_email_message(
    request_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    email_update: RequestEmailUpdate,
) -> RequestResponse:
    """Persist edited email subject/body or regenerate body from request data."""
    request = await get_request_or_404(request_id, session, current_user)

    if email_update.email_subject:
        await RequestDAO.update_fields(
            session, request_id, email_subject=email_update.email_subject
        )
    if (
        email_update.remind_enabled is not None
        and request.reminder_sent_at is None
    ):
        await RequestDAO.update_fields(
            session, request_id, remind_enabled=email_update.remind_enabled
        )

    if email_update.email_message is not None and email_update.refresh_params:
        # the text as edited on screen, with the current parameters
        email_message, _ = refresh_request_email_body(
            email_update.email_message, request, current_user
        )
    elif email_update.email_message is not None:
        email_message = email_update.email_message
    elif request.email_message and request.email_message.strip():
        # back from the letter to the parameters and forward again: keep the
        # user's wording, bring the parameters and description up to date
        email_message, _ = refresh_request_email_body(
            request.email_message, request, current_user
        )
    else:
        email_message = build_request_email_body(request, current_user)
    await RequestDAO.update_fields(
        session,
        request_id,
        email_message=email_message,
    )

    updated = await RequestDAO.get_by_id(session, request_id)
    return RequestResponse.model_validate(updated)


@router.get(
    "/{request_id}/reminder",
    response_model=ReminderStateResponse,
    summary="Who stays silent and whether the reminder already went",
)
async def get_request_reminder(
    request_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ReminderStateResponse:
    request = await get_request_or_404(request_id, session, current_user)
    silent, first_sent_at = await silent_suppliers(session, request.id)
    due_at = (
        add_working_days(first_sent_at, REMINDER_AFTER_WORKING_DAYS)
        if first_sent_at
        else None
    )
    return ReminderStateResponse(
        silent=len(silent),
        remind_enabled=request.remind_enabled,
        reminder_sent_at=request.reminder_sent_at,
        due_at=due_at if request.remind_enabled else None,
        first_sent_at=first_sent_at,
    )


@router.post(
    "/{request_id}/remind",
    response_model=ReminderStateResponse,
    summary="Remind silent suppliers now (once per request)",
)
async def remind_silent_suppliers(
    request_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ReminderStateResponse:
    """The buyer's «Напомнить»: one letter now to every silent supplier."""
    request = await get_request_or_404(request_id, session, current_user)
    if request.is_demo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пример запроса: письма не отправляются",
        )
    if request.reminder_sent_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Напоминание по этому запросу уже отправлено",
        )
    silent, first_sent_at = await silent_suppliers(session, request.id)
    if not silent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Напоминать некому: все ответили или письма не дошли",
        )
    await ensure_can_send_emails(
        session, current_user, pending_count=len(silent)
    )
    queued = await queue_reminders_for_request(
        session,
        SimpleNamespace(id=request.id, user=current_user),
        now=datetime.now(UTC),
        require_delay=False,
    )
    return ReminderStateResponse(
        silent=queued,
        remind_enabled=request.remind_enabled,
        reminder_sent_at=datetime.now(UTC),
        due_at=None,
        first_sent_at=first_sent_at,
    )


@router.post(
    "/{request_id}/close",
    response_model=RequestCloseResponse,
    summary="Close a request",
)
async def close_request(
    request_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> RequestCloseResponse:
    """Set request status to closed; rejects already closed requests."""
    request = await get_request_or_404(request_id, session, current_user)
    if request.status == RequestStatus.CLOSED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Request already closed",
        )
    await RequestDAO.update_fields(
        session, request_id, status=RequestStatus.CLOSED.value
    )
    return RequestCloseResponse(id=request_id)


@router.post(
    "/{request_id}/repeat",
    response_model=RequestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Repeat a request: same letter and suppliers, nothing sent yet",
)
async def repeat_request_endpoint(
    request_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> RequestResponse:
    """New request with the old wording and supplier circle, ready to send."""
    await ensure_module_1_access(session, current_user)
    old = await get_request_or_404(request_id, session, current_user)
    if old.is_demo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пример запроса повторить нельзя",
        )
    new = await repeat_request(session, old, current_user.id)
    logger.info(
        "Request repeated",
        request_id=str(old.id),
        new_request_id=str(new.id),
    )
    return RequestResponse.model_validate(new)


def attachments_total_size(paths: list[str]) -> int:
    """Bytes of the request's files already on disk (missing ones count 0)."""
    total = 0
    for raw in paths:
        try:
            total += Path(raw).stat().st_size
        except OSError:
            continue
    return total


@router.post(
    "/positions/import",
    response_model=PositionsImportResponse,
    summary="Read positions (name · quantity · unit) from the buyer's Excel",
)
async def import_positions(
    file: UploadFile,
    current_user: Annotated[User, Depends(get_current_user)],
    config: Annotated[Config, Depends(get_config_instance)],
) -> PositionsImportResponse:
    """Proposes rows for the request form; nothing is stored."""
    name = (file.filename or "").lower()
    if name.endswith(".xls"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Старый формат .xls: сохраните файл как .xlsx",
        )
    if not name.endswith((".xlsx", ".csv")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нужен файл Excel (.xlsx) или CSV",
        )
    data = await file.read()
    if len(data) > config.max_upload_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Файл слишком большой",
        )
    try:
        parsed = await run_in_threadpool(
            positions_from_csv
            if name.endswith(".csv")
            else positions_from_xlsx,
            data,
        )
    except PositionsImportError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    logger.info(
        "Positions imported",
        user_id=str(current_user.id),
        rows=len(parsed.positions),
    )
    return PositionsImportResponse(
        sheet=parsed.sheet,
        positions=[
            ImportedPositionResponse(**vars(p)) for p in parsed.positions
        ],
        warnings=parsed.warnings,
    )


@router.patch(
    "/{request_id}/stage",
    response_model=RequestResponse,
    summary="Set the request stage by hand, or back to automatic",
)
async def set_request_stage(
    request_id: uuid.UUID,
    body: RequestStageUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> RequestResponse:
    """Черновик / Сбор КП / Анализ by hand; «Закрыт» closes for real.

    ``stage=None`` — automatic again. «Выбран поставщик» comes only from
    choosing the winner (then «Письмо остальным» works).
    """
    request = await get_request_or_404(request_id, session, current_user)
    target = body.stage
    if target == RequestStage.CHOSEN.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="«Выбран поставщик» ставится выбором победителя в сравнении",
        )
    fields: dict = {}
    if target == RequestStage.CLOSED.value:
        fields = {"status": RequestStatus.CLOSED.value, "stage_override": None}
    else:
        if request.status == RequestStatus.CLOSED:
            # reopened: back to work, the letters decide which status
            sent = await EmailMessageDAO.get_message_stats_for_requests(
                session, [request.id]
            )
            letters = sent.get(request.id, (0, 0, 0, 0, 0))[4]
            fields["status"] = (
                RequestStatus.COMPLETED.value
                if letters > 0
                else RequestStatus.ACTIVE.value
            )
        fields["stage_override"] = target
    await RequestDAO.update_fields(session, request_id, **fields)
    fresh = await get_request_or_404(request_id, session, current_user)
    rows = await _request_responses_with_stats(session, [fresh])
    return rows[0]

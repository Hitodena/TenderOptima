import uuid

import httpx
from loguru import logger

from backend.celery_app.celery_config import app
from backend.celery_app.utils import async_task, get_db_manager
from backend.core import get_config
from backend.db.dao import (
    BlacklistedDomainDAO,
    FrontendErrorLogDAO,
    RequestDAO,
    RequestSupplierDAO,
    SearchHistoryDAO,
    SupplierDAO,
)
from backend.enums import RequestStatus, RequestSupplierStatus
from backend.schemas import ParserResult

config = get_config()

PARSER_QUERY_SUFFIX = "от производителя оптом"
_ERROR_DETAIL_MAX = 8000


SNIPPET_MAX_LENGTH = 600


def search_snippet(result: ParserResult) -> str | None:
    """The text the search found about the company, without the page title.

    The parser joins the page title and the search result text into
    ``description`` ("<title>. <text>"); the title already is the
    company name on screen, so only the text after it is kept.
    """
    text = (result.description or "").strip()
    title = (result.page_title or "").strip()
    if title and text.startswith(title):
        text = text[len(title) :].lstrip(" .|—-").strip()
    if not text:
        return None
    if len(text) > SNIPPET_MAX_LENGTH:
        text = text[:SNIPPET_MAX_LENGTH].rsplit(" ", 1)[0] + "…"
    return text


def first_email_per_mailbox(
    candidates: list[tuple[str, "ParserResult"]],
    taken: set[str],
) -> tuple[list[tuple[str, "ParserResult"]], int]:
    """Keep one site per mailbox: several sites with one address get one
    letter. ``taken`` holds addresses already on the request; it is
    extended in place. Returns the kept candidates and how many were
    dropped."""
    kept: list[tuple[str, ParserResult]] = []
    dropped = 0
    for domain, result in candidates:
        email = result.emails[0].strip().lower()
        if email in taken:
            dropped += 1
            continue
        taken.add(email)
        kept.append((domain, result))
    return kept, dropped


def _append_to_query_parts(query: str, suffix: str) -> str:
    parts = [q.strip() for q in query.split(",") if q.strip()]
    if not parts:
        return query
    return ", ".join(f"{q} {suffix}" for q in parts)


def _parser_error_detail(exc: BaseException) -> tuple[str, int | None]:
    """Extract API detail and optional HTTP status from a parser call error."""
    status_code: int | None = None
    if isinstance(exc, httpx.HTTPStatusError):
        status_code = exc.response.status_code
        try:
            payload = exc.response.json()
            detail = payload.get("detail", exc.response.text)
        except Exception:
            detail = exc.response.text or str(exc)
        if isinstance(detail, list):
            detail = str(detail)
        return str(detail)[:_ERROR_DETAIL_MAX], status_code
    if isinstance(exc, httpx.HTTPError):
        return str(exc)[:_ERROR_DETAIL_MAX], status_code
    return str(exc)[:_ERROR_DETAIL_MAX], status_code


async def _log_parser_failure(
    *,
    request_id: str,
    user_id: uuid.UUID | None,
    detail: str,
    status_code: int | None,
) -> None:
    """Persist parser failure into admin-visible frontend_error_logs."""
    db_manager = get_db_manager()
    async with db_manager.session() as session:
        await FrontendErrorLogDAO.create(
            session,
            user_id=user_id,
            message=f"Parser search failed (request_id={request_id})",
            backend_response=detail,
            page_url=f"request:{request_id}",
            request_method="POST",
            request_url=config.parser_url,
            status_code=status_code,
        )


@app.task(
    name="parser.search",
    bind=True,
    soft_time_limit=400,
    time_limit=600,
    max_retries=1,
    default_retry_delay=60,
)
@async_task
async def run_parser_search(self, request_id: str) -> dict:
    db_manager = get_db_manager()
    req_uuid = uuid.UUID(request_id)
    parser_query: str | None = None
    user_uuid: uuid.UUID | None = None
    delivery_region: str | None = None
    excluded_domains: list[str] = []
    async with db_manager.session() as session:
        request = await RequestDAO.get_by_id(session, req_uuid)
        if not request:
            return {"error": "not_found"}
        parser_query = _append_to_query_parts(
            request.query, PARSER_QUERY_SUFFIX
        )
        if request.delivery_region:
            parser_query = f"{parser_query} {request.delivery_region}"
        user_uuid = request.user_id
        delivery_region = request.delivery_region
        excluded_domains = (
            await BlacklistedDomainDAO.get_excluded_domain_names(
                session, user_uuid
            )
        )
        await RequestDAO.update_fields(
            session, req_uuid, status=RequestStatus.SEARCHING.value
        )

    logger.info(
        "Parser search starting",
        request_id=request_id,
        excluded_domains=len(excluded_domains),
    )

    try:
        async with httpx.AsyncClient(timeout=600.0) as client:
            resp = await client.post(
                config.parser_url,
                json={
                    "query": parser_query,
                    "elements": 100,
                    "user_id": str(user_uuid),
                    "region": delivery_region,
                    "excluded_domains": excluded_domains,
                },
            )
            resp.raise_for_status()
            raw_results: list[dict] = resp.json().get("results", [])

        results: list[ParserResult] = []
        skipped_invalid = 0
        for raw in raw_results:
            try:
                results.append(ParserResult(**raw))
            except Exception as exc:
                skipped_invalid += 1
                logger.warning(
                    "Invalid parser result, skipping",
                    request_id=request_id,
                    error=str(exc),
                )

        logger.info(
            "Parser returned results",
            count=len(results),
            skipped_invalid=skipped_invalid,
            request_id=request_id,
        )

        blacklisted_names = {d.lower() for d in excluded_domains}

        saved = 0
        skipped_blacklisted = 0
        skipped_no_email = 0

        candidates: list[tuple[str, ParserResult]] = []
        for result in results:
            if (result.domain or "").lower() in blacklisted_names:
                logger.debug(
                    "Domain blacklisted, skipping", domain=result.domain
                )
                skipped_blacklisted += 1
                continue
            if not result.emails:
                logger.debug("No emails found, skipping", domain=result.domain)
                skipped_no_email += 1
                continue
            candidates.append((result.domain, result))

        async with db_manager.session() as session:
            already = await RequestSupplierDAO.get_by_request(
                session, req_uuid
            )
            taken = {
                (rs.sent_to_email or "").strip().lower()
                for rs in already
                if rs.sent_to_email
            }
            candidates, skipped_same_mailbox = first_email_per_mailbox(
                candidates, taken
            )
            for domain, result in candidates:
                supplier = await SupplierDAO.get_or_create_by_domain(
                    session,
                    domain=domain,
                    defaults={
                        "company_name": result.page_title or domain,
                        "main_email": result.emails[0],
                        "from_source": result.engine,
                        "extra_emails": result.emails,
                    },
                )
                existing = (
                    await RequestSupplierDAO.get_by_request_and_supplier(
                        session,
                        request_id=req_uuid,
                        supplier_id=supplier.id,
                    )
                )
                if not existing:
                    await RequestSupplierDAO.create(
                        session,
                        request_id=req_uuid,
                        supplier_id=supplier.id,
                        sent_to_email=result.emails[0],
                        sent_status=RequestSupplierStatus.PENDING,
                        is_enabled=False,
                        search_snippet=search_snippet(result),
                    )
                    saved += 1

            await SearchHistoryDAO.create(
                session,
                user_id=user_uuid,
                query=parser_query,
                raw_search_body={"results": raw_results},
                results_count=len(results),
                request_id=req_uuid,
            )
            await RequestDAO.update_fields(
                session, req_uuid, status=RequestStatus.ACTIVE.value
            )

        logger.info(
            "Search done",
            request_id=request_id,
            saved=saved,
            skipped_blacklisted=skipped_blacklisted,
            skipped_no_email=skipped_no_email,
            skipped_invalid=skipped_invalid,
            skipped_same_mailbox=skipped_same_mailbox,
        )
        return {
            "saved": saved,
            "skipped_blacklisted": skipped_blacklisted,
            "skipped_no_email": skipped_no_email,
            "skipped_invalid": skipped_invalid,
            "request_id": str(req_uuid),
        }

    except httpx.HTTPError as exc:
        detail, status_code = _parser_error_detail(exc)
        logger.exception(
            "Parser service error in task",
            parser_url=config.parser_url,
            error=detail,
            status_code=status_code,
        )
        async with db_manager.session() as session:
            await RequestDAO.update_fields(
                session, req_uuid, status=RequestStatus.DRAFT.value
            )
        await _log_parser_failure(
            request_id=request_id,
            user_id=user_uuid,
            detail=detail,
            status_code=status_code,
        )
        return {"error": "parser_failed", "detail": detail}

    except Exception as exc:
        detail, status_code = _parser_error_detail(exc)
        logger.exception(
            "Parser search task unexpected failure",
            request_id=request_id,
            error=detail,
        )
        async with db_manager.session() as session:
            await RequestDAO.update_fields(
                session, req_uuid, status=RequestStatus.DRAFT.value
            )
        await _log_parser_failure(
            request_id=request_id,
            user_id=user_uuid,
            detail=detail,
            status_code=status_code,
        )
        return {"error": "failed", "detail": detail}

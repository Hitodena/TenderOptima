"""Model failures in the admin error log (not only in the server log).

The supplier search already reports Yandex's refusal there; the analysis of
supplier letters and the relevance rating failed silently (2026-12-02).
"""

from __future__ import annotations

from loguru import logger


async def log_ai_failure(message: str, where: str, detail: str) -> None:
    """One admin-visible record; a failure to write it is only logged."""
    from backend.celery_app.utils import get_db_manager
    from backend.db.dao import FrontendErrorLogDAO

    try:
        async with get_db_manager().session() as session:
            await FrontendErrorLogDAO.create(
                session,
                user_id=None,
                message=message,
                backend_response=(detail or "")[:4000],
                page_url=where,
                request_method="LLM",
                request_url="model",
                status_code=None,
            )
    except Exception as exc:  # noqa: BLE001 — logging must not break the task
        logger.warning("AI failure not written to admin log", error=str(exc))

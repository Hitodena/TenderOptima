"""Where a request is in the buyer's work, in the buyer's words.

Черновик → Сбор КП → Анализ → Выбран → Закрыт (owner 2026-12-02).
Derived from the stored status and what happened in the threads; the
stored status keeps driving the search and the mailing.
"""

from __future__ import annotations

from enum import StrEnum

from backend.enums import RequestStatus


class RequestStage(StrEnum):
    SEARCHING = "searching"  # «Поиск поставщиков» — the search is running
    DRAFT = "draft"  # «Черновик» — no letter has gone out
    COLLECTING = "collecting"  # «Сбор КП» — letters sent, no offer analysed
    ANALYSIS = "analysis"  # «Анализ» — at least one answer analysed
    CHOSEN = "chosen"  # «Выбран» — a winner is chosen
    CLOSED = "closed"  # «Закрыт» — the buyer closed the request


# stages the buyer may set by hand; «Выбран» only by choosing the winner,
# «Закрыт» closes the request for real (see the stage endpoint)
MANUAL_STAGES = (
    RequestStage.DRAFT,
    RequestStage.COLLECTING,
    RequestStage.ANALYSIS,
)


def request_stage(
    status: str,
    *,
    letters_sent: int,
    has_analysed_answer: bool,
    has_winner: bool,
    override: str | None = None,
) -> RequestStage:
    if status == RequestStatus.CLOSED:
        return RequestStage.CLOSED
    if has_winner:
        return RequestStage.CHOSEN
    if override in {s.value for s in MANUAL_STAGES}:
        return RequestStage(override)
    if has_analysed_answer:
        return RequestStage.ANALYSIS
    if status == RequestStatus.SEARCHING:
        return RequestStage.SEARCHING
    if letters_sent > 0 or status in (
        RequestStatus.QUEUED,
        RequestStatus.COMPLETED,
    ):
        return RequestStage.COLLECTING
    return RequestStage.DRAFT

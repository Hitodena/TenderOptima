"""Черновик → Сбор КП → Анализ → Выбран → Закрыт: one case per edge."""

from __future__ import annotations

import pytest

from backend.enums import RequestStatus as S
from backend.utils.request_stage import RequestStage as St
from backend.utils.request_stage import request_stage


def stage(status, sent=0, analysed=False, winner=False):
    return request_stage(
        status,
        letters_sent=sent,
        has_analysed_answer=analysed,
        has_winner=winner,
    )


@pytest.mark.parametrize("status", [S.DRAFT, S.ACTIVE])
def test_nothing_sent_is_a_draft(status) -> None:
    # «Активный» right after the search used to look like a working request
    assert stage(status) == St.DRAFT


def test_the_search_is_running() -> None:
    assert stage(S.SEARCHING) == St.SEARCHING


@pytest.mark.parametrize("status", [S.QUEUED, S.COMPLETED])
def test_mailing_started_or_done_collects_offers(status) -> None:
    assert stage(status) == St.COLLECTING


def test_letters_sent_to_added_suppliers_collect_offers() -> None:
    # more suppliers added later: the request is active again but letters went out
    assert stage(S.ACTIVE, sent=3) == St.COLLECTING


def test_first_analysed_answer_starts_the_analysis() -> None:
    assert stage(S.COMPLETED, sent=5, analysed=True) == St.ANALYSIS


def test_a_winner_means_chosen() -> None:
    assert stage(S.COMPLETED, sent=5, analysed=True, winner=True) == St.CHOSEN
    # a winner chosen before any analysis finished is still chosen
    assert stage(S.COMPLETED, sent=5, winner=True) == St.CHOSEN


def test_closed_wins_over_everything() -> None:
    assert stage(S.CLOSED) == St.CLOSED
    assert stage(S.CLOSED, sent=5, analysed=True, winner=True) == St.CLOSED

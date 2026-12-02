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


def test_a_stage_set_by_hand_is_shown() -> None:
    assert (
        request_stage(
            S.COMPLETED,
            letters_sent=5,
            has_analysed_answer=True,
            has_winner=False,
            override="collecting",
        )
        == St.COLLECTING
    )
    assert (
        request_stage(
            S.ACTIVE,
            letters_sent=0,
            has_analysed_answer=False,
            has_winner=False,
            override="analysis",
        )
        == St.ANALYSIS
    )


def test_by_hand_never_hides_the_winner_or_the_close() -> None:
    assert (
        request_stage(
            S.COMPLETED,
            letters_sent=5,
            has_analysed_answer=True,
            has_winner=True,
            override="draft",
        )
        == St.CHOSEN
    )
    assert (
        request_stage(
            S.CLOSED,
            letters_sent=5,
            has_analysed_answer=True,
            has_winner=False,
            override="analysis",
        )
        == St.CLOSED
    )


@pytest.mark.parametrize("bad", ["chosen", "closed", "nonsense", ""])
def test_chosen_and_closed_cannot_be_set_as_a_label(bad) -> None:
    # «Выбран» only through the winner, «Закрыт» only by closing
    assert (
        request_stage(
            S.COMPLETED,
            letters_sent=5,
            has_analysed_answer=False,
            has_winner=False,
            override=bad,
        )
        == St.COLLECTING
    )

"""«Письмо остальным»: who gets the letter and who never does."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

from backend.services.decline_letters import select_decline_targets


def rs(winner=False, sent=False):
    return SimpleNamespace(
        id=uuid.uuid4(),
        is_winner=winner,
        decline_sent_at="2026-12-02" if sent else None,
    )


def test_answered_suppliers_except_the_winner_get_it() -> None:
    winner, a, b = rs(winner=True), rs(), rs()
    rows = [winner, a, b]
    t = select_decline_targets(
        rows, [winner.id, a.id, b.id], {winner.id, a.id, b.id}
    )
    assert t.send == [a.id, b.id]
    assert t.skipped == {str(winner.id): "winner"}


def test_never_twice() -> None:
    a = rs(sent=True)
    t = select_decline_targets([a], [a.id], {a.id})
    assert t.send == []
    assert t.skipped == {str(a.id): "already_sent"}


def test_silent_suppliers_are_not_written_to() -> None:
    a = rs()
    t = select_decline_targets([a], [a.id], set())
    assert t.skipped == {str(a.id): "no_answer"}


def test_a_supplier_of_another_request_is_refused() -> None:
    a = rs()
    stranger = uuid.uuid4()
    t = select_decline_targets([a], [stranger], {a.id})
    assert t.send == []
    assert t.skipped == {str(stranger): "not_in_request"}


def test_the_same_supplier_twice_in_one_call_gets_one_letter() -> None:
    a = rs()
    t = select_decline_targets([a], [a.id, a.id], {a.id})
    assert t.send == [a.id]

"""Search results: the company text under the domain, one site per mailbox."""

import pytest

from backend.celery_app.tasks.parser_tasks import (
    SNIPPET_MAX_LENGTH,
    first_email_per_mailbox,
    search_snippet,
)
from backend.schemas import ParserResult


def _result(domain="a.by", emails=("info@a.by",), **kw):
    return ParserResult(
        user_id="u", query="q", domain=domain, emails=list(emails), **kw
    )


def test_title_is_cut_off_the_description():
    r = _result(
        page_title="Гофроупаковка | ГофроТех",
        description="Гофроупаковка | ГофроТех. Коробки из гофрокартона.",
    )
    assert search_snippet(r) == "Коробки из гофрокартона."


def test_description_without_title_stays_whole():
    r = _result(page_title="Главная", description="Производство коробок.")
    assert search_snippet(r) == "Производство коробок."


@pytest.mark.parametrize(
    ("title", "description"),
    [(None, None), ("Заголовок", "Заголовок"), ("Заголовок", "   ")],
)
def test_nothing_left_gives_none(title, description):
    r = _result(page_title=title, description=description)
    assert search_snippet(r) is None


def test_long_text_is_cut_on_a_word():
    r = _result(description="слово " * 300)
    text = search_snippet(r)
    assert text.endswith("…")
    assert len(text) <= SNIPPET_MAX_LENGTH + 1


def test_one_site_per_mailbox_keeps_the_first():
    a = _result("optopack.by", ["optopack.by@yandex.by"])
    b = _result("korobki-opt.by", ["OptoPack.by@yandex.by "])
    c = _result("fsu.by", ["sales@fsu.by"])
    kept, dropped = first_email_per_mailbox(
        [(a.domain, a), (b.domain, b), (c.domain, c)], set()
    )
    assert [d for d, _ in kept] == ["optopack.by", "fsu.by"]
    assert dropped == 1


def test_address_already_on_the_request_is_skipped():
    taken = {"sales@fsu.by"}
    c = _result("fsu.by", ["sales@fsu.by"])
    kept, dropped = first_email_per_mailbox([(c.domain, c)], taken)
    assert kept == []
    assert dropped == 1


def test_taken_set_grows():
    taken: set[str] = set()
    a = _result("a.by", ["x@a.by"])
    first_email_per_mailbox([(a.domain, a)], taken)
    assert taken == {"x@a.by"}

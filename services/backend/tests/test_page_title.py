"""Titles without «Главная», «Контакты» and the like (owner 2026-12-03)."""

import pytest

from backend.celery_app.tasks.parser_tasks import company_name, search_snippet
from backend.schemas import ParserResult
from backend.utils.page_title import meaningful_title


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Главная — Sigma Tech", "Sigma Tech"),
        ("Sigma Tech | Главная", "Sigma Tech"),
        ("Контакты - ООО «Кварц»", "ООО «Кварц»"),
        ("ООО «Кварц» · О компании", "ООО «Кварц»"),
        (
            "Трубки кварцевые — купить у производителя | ТКК",
            "Трубки кварцевые — купить у производителя — ТКК",
        ),
        ("Труба 20/25 мм", "Труба 20/25 мм"),
        ("Кварц-Сервис", "Кварц-Сервис"),
        ("Добро пожаловать!", None),
        ("Главная", None),
        ("Контакты | quartz33.ru", None),
        ("HOME PAGE", None),
        ("", None),
        (None, None),
    ],
)
def test_generic_parts_are_dropped(title, expected) -> None:
    assert meaningful_title(title, "quartz33.ru") == expected


def _result(**kw):
    return ParserResult(user_id="u", query="q", domain="tkk.ru", **kw)


def test_company_name_falls_back_to_the_site() -> None:
    assert company_name(_result(page_title="Главная"), "tkk.ru") == "tkk.ru"
    assert company_name(_result(page_title="Главная | ТКК"), "tkk.ru") == "ТКК"


def test_found_title_goes_first() -> None:
    r = _result(
        page_title="ТКК",
        description="ТКК. Трубки из кварцевого стекла диаметром от 2 мм...",
        found_title="Трубки кварцевые купить",
    )
    assert search_snippet(r) == (
        "Трубки кварцевые купить. Трубки из кварцевого стекла диаметром от 2 мм..."
    )


@pytest.mark.parametrize("found", ["Главная", "Контакты", "ТКК", None])
def test_found_title_that_says_nothing_is_left_out(found) -> None:
    r = _result(
        page_title="ТКК", description="ТКК. Производство.", found_title=found
    )
    assert search_snippet(r) == "Производство."


def test_only_a_found_title() -> None:
    r = _result(
        page_title="ТКК", description="ТКК", found_title="Кварцевое стекло"
    )
    assert search_snippet(r) == "Кварцевое стекло"

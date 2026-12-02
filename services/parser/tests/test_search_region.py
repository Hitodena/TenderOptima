"""The buyer's region → Yandex region, and the country once in the query."""

import pytest

from search_manager import resolve_search_region


@pytest.mark.parametrize(
    ("region", "expected"),
    [
        ("Беларусь", (149, "SEARCH_TYPE_BE", True)),
        ("беларусь ", (149, "SEARCH_TYPE_BE", True)),
        ("РБ", (149, "SEARCH_TYPE_BE", True)),
        ("Россия", (225, "SEARCH_TYPE_RU", True)),
        ("РФ", (225, "SEARCH_TYPE_RU", True)),
        ("Казахстан", (159, "SEARCH_TYPE_KK", True)),
        ("Узбекистан", (171, "SEARCH_TYPE_UZ", True)),
    ],
)
def test_country_is_a_region_and_a_word(region, expected) -> None:
    assert resolve_search_region(region) == expected


def test_a_city_stays_in_the_query() -> None:
    assert resolve_search_region("Минск") == (149, "SEARCH_TYPE_BE", True)


def test_no_region() -> None:
    assert resolve_search_region("") == (149, "SEARCH_TYPE_BE", False)


def test_the_country_word_goes_in_once() -> None:
    from search_manager import _prepare_query

    assert (
        _prepare_query("кварцевое стекло от производителя оптом", "Беларусь")
        == "кварцевое стекло от производителя оптом беларусь"
    )

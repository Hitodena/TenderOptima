"""The buyer's region → Yandex region; country never as a query word."""

import pytest

from search_manager import resolve_search_region


@pytest.mark.parametrize(
    ("region", "expected"),
    [
        ("Беларусь", (149, "SEARCH_TYPE_BE", False)),
        ("беларусь ", (149, "SEARCH_TYPE_BE", False)),
        ("РБ", (149, "SEARCH_TYPE_BE", False)),
        ("Россия", (225, "SEARCH_TYPE_RU", False)),
        ("РФ", (225, "SEARCH_TYPE_RU", False)),
        ("Казахстан", (159, "SEARCH_TYPE_KK", False)),
        ("Узбекистан", (171, "SEARCH_TYPE_UZ", False)),
    ],
)
def test_country_is_a_region(region, expected) -> None:
    assert resolve_search_region(region) == expected


def test_a_city_stays_in_the_query() -> None:
    assert resolve_search_region("Минск") == (149, "SEARCH_TYPE_BE", True)


def test_no_region() -> None:
    assert resolve_search_region("") == (149, "SEARCH_TYPE_BE", False)

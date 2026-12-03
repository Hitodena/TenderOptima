"""Sites that are never suppliers are dropped; shops on builders stay."""

import pytest

from stop_sites import is_stop_site


@pytest.mark.parametrize(
    "host",
    [
        "vedomosti.ru",
        "www.vedomosti.ru",
        "b2b-postavki.ru",
        "nethouse.ru",
        "spb.pulscen.ru",
        "market.yandex.ru",
        "ru.wikipedia.org",
        "minsk.2gis.by",
        "https://hh.ru/vacancy/1",
    ],
)
def test_not_a_supplier(host) -> None:
    assert is_stop_site(host)


@pytest.mark.parametrize(
    "host",
    [
        "kvarc-shop.nethouse.ru",  # a real shop on the builder
        "quartz.tilda.ws",
        "quartzglass.ru",
        "ahm.by",
        "rbc-steklo.ru",  # only a whole label matches
        "myvedomosti.ru",
        "",
    ],
)
def test_suppliers_stay(host) -> None:
    assert not is_stop_site(host)

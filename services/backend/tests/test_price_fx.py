"""Prices in another currency: converted by the official rate, or left out."""

from __future__ import annotations

from backend.utils.price_units import PriceCell, compare_prices, percent_vs_min

RATES = {"BYN": 1.0, "USD": 3.0, "RUB": 0.0365}


def fx(src, dst):
    a, b = RATES.get(src), RATES.get(dst)
    return a / b if a and b else None


def cell(value, currency, total=None):
    return PriceCell(
        numeric=value,
        offer_value=f"{value} {currency}",
        currency=currency,
        unit="шт",
        total_without_vat=total,
        total_currency=currency if total else None,
        total_offer_value=f"{total} {currency}" if total else None,
    )


def row(cells, with_fx=True):
    return compare_prices(
        cells,
        unit_price=True,
        without_vat=True,
        region="Беларусь",
        fx=fx if with_fx else None,
    )


def test_without_rates_another_currency_is_left_out() -> None:
    r = row(
        {"a": cell(30, "BYN"), "b": cell(32, "BYN"), "c": cell(10, "USD")},
        False,
    )
    assert r.reference_currency == "BYN"
    assert not r.verdicts["c"].comparable
    assert "другая валюта (USD)" in r.verdicts["c"].note


def test_with_rates_it_is_converted_into_the_main_currency() -> None:
    r = row({"a": cell(30, "BYN"), "b": cell(32, "BYN"), "c": cell(10, "USD")})
    c = r.verdicts["c"]
    assert c.comparable
    assert c.normalized == 30.0  # 10 USD × 3
    assert "пересчитано по курсу: 10 USD → 30 BYN" in c.note
    # ranked with the others: same price as the cheapest
    assert percent_vs_min(r)["c"] == 0.0


def test_a_tie_of_currencies_takes_the_local_one() -> None:
    r = row({"a": cell(30, "BYN"), "c": cell(10, "USD")})
    assert r.reference_currency == "BYN"
    assert r.verdicts["c"].normalized == 30.0


def test_unknown_currency_rate_is_said_plainly() -> None:
    r = row({"a": cell(30, "BYN"), "b": cell(31, "BYN"), "c": cell(10, "EUR")})
    assert not r.verdicts["c"].comparable
    assert "курса нет" in r.verdicts["c"].note


def test_the_supplier_total_is_checked_in_its_own_currency() -> None:
    # 10 USD × 100 pcs = 1000 USD: converted price must still match the total
    cells = {
        "a": cell(30, "BYN", total=3000),
        "b": cell(30.5, "BYN", total=3050),
        "c": cell(10, "USD", total=1000),
    }
    r = row(cells)
    assert r.verdicts["c"].comparable, r.verdicts["c"].note

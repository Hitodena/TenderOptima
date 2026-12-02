"""Official rates: parsing the three banks, the bank by region, the note."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from backend.utils.fx_rates import (
    CBR,
    NBK,
    NBRB,
    FxTable,
    bank_for_region,
    parse_cbr,
    parse_nbk,
    parse_nbrb,
)

FIX = Path(__file__).parent / "fixtures" / "fx"


def nbrb():
    return parse_nbrb(
        json.loads((FIX / "nbrb_2026-11-28.json").read_text("utf-8"))
    )


def test_nbrb_scale_is_divided() -> None:
    rates = nbrb()
    assert rates["BYN"] == 1.0
    assert rates["USD"] == pytest.approx(3.0061)
    assert rates["RUB"] == pytest.approx(0.036581)  # 100 RUB = 3.6581
    assert rates["KZT"] == pytest.approx(0.0065659)  # 1000 KZT


def test_cbr_windows_1251_and_commas() -> None:
    rates = parse_cbr((FIX / "cbr_2026-11-28.xml").read_bytes())
    assert rates["RUB"] == 1.0
    assert rates["USD"] == pytest.approx(82.2732)
    assert rates["BYN"] == pytest.approx(27.3651)
    assert rates["KZT"] == pytest.approx(0.179303)  # 100 KZT


def test_nbk_rss() -> None:
    rates = parse_nbk((FIX / "nbk_2026-11-28.xml").read_bytes())
    assert rates["KZT"] == 1.0
    assert rates["USD"] == pytest.approx(458.13)
    assert rates["RUB"] == pytest.approx(5.58)


@pytest.mark.parametrize(
    ("region", "bank"),
    [
        ("Беларусь", NBRB),
        ("Минск", NBRB),
        ("Россия", CBR),
        ("Москва", CBR),
        ("Казахстан", NBK),
        ("Алматы", NBK),
        ("Польша", NBRB),  # any other country: НБ РБ
        (None, NBRB),
    ],
)
def test_bank_by_region(region, bank) -> None:
    assert bank_for_region(region) is bank


def test_cross_rate_through_the_base_currency() -> None:
    table = FxTable(NBRB, date(2026, 11, 28), nbrb())
    # USD → RUB through BYN: 3.0061 / 0.036581
    assert table.rate("USD", "RUB") == pytest.approx(82.177, rel=1e-3)
    assert table.rate("BYN", "BYN") == 1.0
    assert table.rate("XYZ", "BYN") is None


def test_note_names_bank_date_and_only_used_rates() -> None:
    table = FxTable(NBRB, date(2026, 11, 28), nbrb())
    assert table.note() is None
    table.rate("USD", "BYN")
    table.rate("RUB", "BYN")
    note = table.note()
    assert note is not None
    assert "НБ РБ на 28.11.2026" in note
    assert "1 USD = 3,0061 BYN" in note
    assert "100 RUB = 3,6581 BYN" in note
    assert "EUR" not in note

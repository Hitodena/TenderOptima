"""Official exchange rates for the comparison table (owner 2026-12-02).

The table stays in its main currency; a price in another currency is
converted by the national bank of the buyer's country on the date of the
latest offer letter, and the table says so under it. Only three sources:
НБ РБ (Belarus and any other country), ЦБ РФ (Russia), НБ РК (Kazakhstan).
A rate for a past date never changes, so it is cached for good.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import Any

import httpx
from loguru import logger

from backend.utils.price_units import local_ruble

_KAZAKHSTAN_MARKERS = (
    "казахстан",
    "алматы",
    "алма-ата",
    "астана",
    "нур-султан",
    "караганд",
    "шымкент",
    "актобе",
    "павлодар",
    "усть-каменогорск",
    "атырау",
)


@dataclass(frozen=True)
class Bank:
    code: str  # NBRB / CBR / NBK
    name: str  # «НБ РБ» — shown under the table
    base: str  # BYN / RUB / KZT


NBRB = Bank("NBRB", "НБ РБ", "BYN")
CBR = Bank("CBR", "ЦБ РФ", "RUB")
NBK = Bank("NBK", "НБ РК", "KZT")


def bank_for_region(region: str | None) -> Bank:
    """Russia → ЦБ РФ, Kazakhstan → НБ РК, Belarus and the rest → НБ РБ."""
    text = (region or "").lower().replace("ё", "е")
    if any(m in text for m in _KAZAKHSTAN_MARKERS) or re.search(
        r"(?<![а-яa-z])рк(?![а-яa-z])", text
    ):
        return NBK
    if local_ruble(region) == "RUB":
        return CBR
    return NBRB


# ------------------------------------------------------------ parsers


def _num(text: str) -> float:
    return float(text.strip().replace(",", ".").replace("\u00a0", ""))


def parse_nbrb(payload: list[dict[str, Any]]) -> dict[str, float]:
    """api.nbrb.by: BYN per one unit of each currency."""
    rates = {"BYN": 1.0}
    for row in payload:
        code = str(row.get("Cur_Abbreviation") or "").upper()
        scale = row.get("Cur_Scale") or 1
        value = row.get("Cur_OfficialRate")
        if code and value:
            rates[code] = float(value) / float(scale)
    return rates


def parse_cbr(xml_bytes: bytes) -> dict[str, float]:
    """cbr.ru XML_daily: RUB per one unit (windows-1251, comma decimals)."""
    rates = {"RUB": 1.0}
    root = ET.fromstring(xml_bytes)
    for valute in root.iter("Valute"):
        code = (valute.findtext("CharCode") or "").upper()
        nominal = valute.findtext("Nominal") or "1"
        value = valute.findtext("Value")
        if code and value:
            rates[code] = _num(value) / _num(nominal)
    return rates


def parse_nbk(xml_bytes: bytes) -> dict[str, float]:
    """nationalbank.kz rss: KZT per one unit."""
    rates = {"KZT": 1.0}
    root = ET.fromstring(xml_bytes)
    for item in root.iter("item"):
        code = (item.findtext("title") or "").strip().upper()
        value = item.findtext("description")
        quant = item.findtext("quant") or "1"
        if code and value:
            rates[code] = _num(value) / _num(quant)
    return rates


# ------------------------------------------------------------ fetching

_CACHE: dict[tuple[str, date], dict[str, float]] = {}


async def fetch_rates(bank: Bank, on: date) -> dict[str, float] | None:
    """Rates of ``bank`` on ``on``: base currency per one unit; None if down."""
    key = (bank.code, on)
    if key in _CACHE:
        return _CACHE[key]
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            if bank is NBRB:
                resp = await client.get(
                    "https://api.nbrb.by/exrates/rates",
                    params={"ondate": on.isoformat(), "periodicity": 0},
                )
                resp.raise_for_status()
                rates = parse_nbrb(resp.json())
            elif bank is CBR:
                resp = await client.get(
                    "https://www.cbr.ru/scripts/XML_daily.asp",
                    params={"date_req": on.strftime("%d/%m/%Y")},
                )
                resp.raise_for_status()
                rates = parse_cbr(resp.content)
            else:
                resp = await client.get(
                    "https://nationalbank.kz/rss/get_rates.cfm",
                    params={"fdate": on.strftime("%d.%m.%Y")},
                )
                resp.raise_for_status()
                rates = parse_nbk(resp.content)
    except (httpx.HTTPError, ET.ParseError, ValueError) as exc:
        logger.warning(
            "Exchange rates unavailable",
            bank=bank.code,
            on=str(on),
            error=str(exc),
        )
        return None
    if len(rates) < 2:
        return None
    # today's table may still change during the day: cache past dates only
    if on < date.today():
        _CACHE[key] = rates
    return rates


# ------------------------------------------------------------ conversion


@dataclass
class FxTable:
    """One bank, one date: converts and remembers what it converted."""

    bank: Bank
    on: date
    rates: dict[str, float]
    used: dict[str, str] = field(default_factory=dict)  # USD → main currency

    def rate(self, src: str, dst: str) -> float | None:
        if src == dst:
            return 1.0
        a, b = self.rates.get(src), self.rates.get(dst)
        if not a or not b:
            return None
        self.used[src] = dst
        return a / b

    def converter(self) -> Callable[[str, str], float | None]:
        return self.rate

    def note(self) -> str | None:
        """«Пересчёт в BYN по курсу НБ РБ на 28.11.2026 …: 1 USD = 3,0061 BYN»."""
        if not self.used:
            return None
        parts = []
        targets = sorted(set(self.used.values()))
        for src, dst in sorted(self.used.items()):
            value = self.rates[src] / self.rates[dst]
            unit = 1
            while value < 1 and unit < 10000:  # 100 RUB = 3,6581 BYN
                unit *= 10
                value *= 10
            parts.append(f"{unit} {src} = {_ru(value)} {dst}")
        return (
            f"Цены в другой валюте пересчитаны в {', '.join(targets)} по курсу "
            f"{self.bank.name} на {self.on.strftime('%d.%m.%Y')} "
            f"(дата последнего КП): {'; '.join(parts)}"
        )


def _ru(value: float) -> str:
    return f"{value:.4f}".replace(".", ",")

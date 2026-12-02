"""The sample request's analysis is ready-made and readable by the comparison."""

import pytest

from backend.schemas.analysis import EmailAnalysisResult
from backend.services.onboarding_demo import (
    DEMO_REQUIREMENTS,
    DEMO_SUPPLIERS,
    demo_analysis,
)


@pytest.mark.parametrize("role", ["full", "gaps", "pricey", "refusal"])
def test_every_answering_supplier_has_a_valid_analysis(role) -> None:
    result = EmailAnalysisResult(**demo_analysis(role))
    assert [m.requirement for m in result.matches] == DEMO_REQUIREMENTS


@pytest.mark.parametrize("role", ["auto", "silent"])
def test_no_analysis_for_auto_reply_or_silence(role) -> None:
    assert demo_analysis(role) is None


def test_gaps_supplier_misses_delivery_time_and_warranty_then_fills_them() -> (
    None
):
    first = EmailAnalysisResult(**demo_analysis("gaps"))
    missing = {
        m.requirement for m in first.matches if m.status.value == "missing"
    }
    assert missing == {"Сроки поставки", "Гарантия"}
    after = EmailAnalysisResult(**demo_analysis("gaps", follow_up=True))
    assert all(m.status.value == "met" for m in after.matches)


def test_a_thank_you_follow_up_keeps_the_offer() -> None:
    assert demo_analysis("full", follow_up=True) == demo_analysis("full")


def test_prices_are_numbers_for_the_comparison() -> None:
    prices = {
        role: next(
            m["numeric_value"]
            for m in demo_analysis(role)["matches"]
            if m["requirement"] == "Цена за единицу без НДС"
        )
        for role in ("full", "gaps", "pricey")
    }
    assert prices == {"full": 98.5, "gaps": 94.0, "pricey": 104.2}


def test_no_letter_names() -> None:
    names = [s.name for s in DEMO_SUPPLIERS]
    assert not any(n.startswith("Поставщик ") for n in names)
    assert len(set(names)) == len(names)

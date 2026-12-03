"""The model's marks: read safely, sorted, never crash the search."""

import pytest

from backend.services import supplier_relevance as sr


def test_prompt_lists_every_row_with_its_number() -> None:
    text = sr.build_prompt(
        "кварцевое стекло",
        [
            {
                "domain": "tkk-quartz.ru",
                "title": "Кварцевое стекло",
                "text": "трубы",
            },
            {
                "domain": "vicostone.ru",
                "title": "Кварцевый агломерат",
                "text": None,
            },
        ],
    )
    assert "Товар: кварцевое стекло" in text
    assert "0. tkk-quartz.ru | Кварцевое стекло | трубы" in text
    assert "1. vicostone.ru | Кварцевый агломерат |" in text


def test_long_text_is_cut() -> None:
    text = sr.build_prompt(
        "x", [{"domain": "a.ru", "title": "t", "text": "я" * 999}]
    )
    assert len(text) < 400


def test_marks_are_read_and_junk_skipped() -> None:
    answer = {
        "items": [
            {"i": 0, "r": "relevant"},
            {"i": 1, "r": "off"},
            {"i": 2, "r": "maybe"},  # unknown mark
            {"i": 9, "r": "relevant"},  # no such row
            "garbage",
            {"i": "3", "r": "adjacent"},  # not a number
        ]
    }
    assert sr.parse_marks(answer, 4) == {0: "relevant", 1: "off"}


@pytest.mark.parametrize("answer", [None, [], {}, {"items": None}, "text"])
def test_any_answer_shape_is_safe(answer) -> None:
    assert sr.parse_marks(answer, 3) == {}


def test_sort_order() -> None:
    marks = ["off", None, "adjacent", "relevant"]
    assert sorted(marks, key=sr.relevance_sort_key) == [
        "relevant",
        "adjacent",
        None,
        "off",
    ]


@pytest.mark.asyncio
async def test_a_failing_model_gives_no_marks(monkeypatch) -> None:
    from backend.services.llm import client

    async def boom(*_a, **_k):
        raise RuntimeError("model down")

    monkeypatch.setattr(client.llm_client, "complete", boom)
    assert await sr.rate_relevance("x", [{"domain": "a.ru"}]) == {}


@pytest.mark.asyncio
async def test_no_rows_no_call() -> None:
    assert await sr.rate_relevance("x", []) == {}


@pytest.mark.asyncio
async def test_uses_the_relevance_model(monkeypatch) -> None:
    from backend.core.config import get_config

    config = get_config()
    from backend.services.llm import client

    seen: dict = {}

    async def fake(_s, _u, **k):
        seen.update(k)
        return {"items": [{"i": 0, "r": "off"}]}

    monkeypatch.setattr(client.llm_client, "complete", fake)
    monkeypatch.setattr(config, "openai_model_relevance", "cheap/model")
    assert await sr.rate_relevance("x", [{"domain": "a.ru"}]) == {0: "off"}
    assert seen["model"] == "cheap/model"


def test_relevance_model_falls_back(monkeypatch) -> None:
    from backend.core.config import get_config

    config = get_config()

    monkeypatch.setattr(config, "openai_model_relevance", "  ")
    assert config.openai_model_for_relevance() == config.openai_model

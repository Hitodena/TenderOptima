"""Daytime search goes through the synchronous Yandex call, no polling."""

import asyncio
import base64

import yandex_parser as yp

XML = """<?xml version="1.0" encoding="utf-8"?><yandexsearch><response><results>
<grouping><group><categ attr="d" name="www.korobki.by"/><doc><url>https://korobki.by/</url>
<title>Коробки</title><passages><passage>гофрокоробки</passage></passages></doc></group>
</grouping></results></response></yandexsearch>"""


def _run(monkeypatch, mode: str) -> tuple[list, list, list]:
    calls: list = []
    polls: list = []

    async def fake_post(*args, url=yp.API_URL_POST, **kwargs):
        calls.append(url)
        if url == yp.API_URL_SYNC:
            return {"rawData": base64.b64encode(XML.encode()).decode()}
        return {"id": "op1"}

    async def fake_poll(*args, **kwargs):
        polls.append(1)
        return {
            "response": {"rawData": base64.b64encode(XML.encode()).decode()}
        }

    monkeypatch.setattr(yp, "SEARCH_MODE", mode)
    monkeypatch.setattr(yp, "post_search", fake_post)
    monkeypatch.setattr(yp, "poll_search", fake_poll)
    out = asyncio.run(
        yp.yandex_fetch_all("k", "f", "u", "гофрокоробки", total_results=10)
    )
    return out, calls, polls


def test_sync_mode_reads_the_answer_at_once(monkeypatch) -> None:
    out, calls, polls = _run(monkeypatch, "sync")
    assert calls == [yp.API_URL_SYNC]
    assert polls == []
    assert [r["domain"] for r in out] == ["korobki.by"]


def test_async_mode_still_polls(monkeypatch) -> None:
    out, calls, polls = _run(monkeypatch, "async")
    assert calls == [yp.API_URL_POST]
    assert polls == [1]
    assert [r["domain"] for r in out] == ["korobki.by"]

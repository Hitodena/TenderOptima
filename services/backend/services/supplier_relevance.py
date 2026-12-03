"""Is a found company a supplier of what the buyer asked for?

One model call per search over all found rows (domain, page title, the
text the search found). Each row gets «relevant», «adjacent» or «off».
The buyer still decides: off-topic rows are folded under «Возможно не
по теме», nothing is removed. Any failure → no marks, the list as before.
"""

from __future__ import annotations

import asyncio
from typing import Any

from loguru import logger

RELEVANT = "relevant"
ADJACENT = "adjacent"
OFF = "off"
_MARKS = {RELEVANT, ADJACENT, OFF}
_TIMEOUT = 90  # seconds; the search itself already took a minute or two
_TEXT_MAX = 300

SYSTEM = """Ты помогаешь закупщику отобрать поставщиков. Тебе дают товар,
который он ищет, и список сайтов из поиска: домен, заголовок страницы,
фрагмент текста. Для каждого сайта реши:
- "relevant" — компания производит или продаёт именно этот товар
  (или изделия из него), ей можно отправить запрос коммерческого предложения;
- "adjacent" — смежный товар или общий профиль, где этот товар может быть
  (например, оптика для кварцевого стекла, стекло вообще), стоит проверить;
- "off" — не по теме: другой товар со схожим словом (кварцевый камень и
  песок для «кварцевого стекла»), услуги, новости, каталоги, справочники,
  маркетплейсы, исследования рынка.
Если данных мало — "adjacent". Отвечай только JSON:
{"items": [{"i": <номер>, "r": "relevant"|"adjacent"|"off"}]}"""


def build_prompt(query: str, rows: list[dict[str, Any]]) -> str:
    lines = [f"Товар: {query}", "", "Сайты:"]
    for i, row in enumerate(rows):
        title = " ".join(str(row.get("title") or "").split())[:150]
        text = " ".join(str(row.get("text") or "").split())[:_TEXT_MAX]
        lines.append(f"{i}. {row.get('domain')} | {title} | {text}")
    return "\n".join(lines)


def parse_marks(answer: Any, count: int) -> dict[int, str]:
    """Row number → mark; anything unexpected is skipped."""
    items = answer.get("items") if isinstance(answer, dict) else None
    marks: dict[int, str] = {}
    for item in items or []:
        if not isinstance(item, dict):
            continue
        idx, mark = item.get("i"), item.get("r")
        if isinstance(idx, int) and 0 <= idx < count and mark in _MARKS:
            marks[idx] = mark
    return marks


async def rate_relevance(
    query: str, rows: list[dict[str, Any]]
) -> dict[int, str]:
    if not rows:
        return {}
    from backend.core.config import get_config
    from backend.services.llm.client import llm_client

    try:
        answer = await asyncio.wait_for(
            llm_client.complete(
                SYSTEM,
                build_prompt(query, rows),
                model=get_config().openai_model_for_relevance(),
            ),
            timeout=_TIMEOUT,
        )
    except Exception as exc:  # noqa: BLE001 — marks are optional
        logger.warning("Relevance rating failed", error=str(exc))
        from backend.utils.ai_failure_log import log_ai_failure

        await log_ai_failure(
            "Relevance rating failed",
            f"query={query[:100]}",
            f"{type(exc).__name__}: {exc}",
        )
        return {}
    marks = parse_marks(answer, len(rows))
    logger.info(
        "Relevance rated",
        rows=len(rows),
        relevant=sum(1 for m in marks.values() if m == RELEVANT),
        off=sum(1 for m in marks.values() if m == OFF),
    )
    return marks


def relevance_sort_key(mark: str | None) -> int:
    return {RELEVANT: 0, ADJACENT: 1, None: 2, OFF: 3}.get(mark, 2)

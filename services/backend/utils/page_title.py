"""Page titles without the words every site has.

«Главная — Sigma Tech» says «Sigma Tech»; «Контакты», «Главная» or
«Добро пожаловать» alone say nothing, so such a title is not shown
(owner 2026-12-03). A title is cut into parts on the usual separators
(«|», «—», « - », «:», «·», «/»), the parts that are only such words
or only the site's address are dropped, the rest is kept in order.
"""

from __future__ import annotations

import re

_GENERIC = {
    "главная",
    "главная страница",
    "на главную",
    "домашняя страница",
    "стартовая страница",
    "home",
    "home page",
    "homepage",
    "main",
    "main page",
    "index",
    "start",
    "контакты",
    "наши контакты",
    "контактная информация",
    "контакты и реквизиты",
    "реквизиты",
    "contacts",
    "contact",
    "contact us",
    "о компании",
    "о нас",
    "о предприятии",
    "о заводе",
    "about",
    "about us",
    "добро пожаловать",
    "добро пожаловать на сайт",
    "welcome",
    "официальный сайт",
    "официальный сайт компании",
    "сайт",
    "сайт компании",
    "каталог",
    "каталог продукции",
    "каталог товаров",
    "продукция",
    "товары",
    "услуги",
    "новости",
    "статьи",
    "блог",
    "цены",
    "прайс",
    "прайс-лист",
    "доставка",
    "оплата",
    "доставка и оплата",
    "вакансии",
    "документы",
    "сертификаты",
    "отзывы",
    "галерея",
    "фотогалерея",
    "карта сайта",
    "поиск",
    "интернет-магазин",
    "страница не найдена",
    "page not found",
    "404",
    "untitled",
    "без названия",
}

# «/» and dashes only with spaces around: «Труба 20/25», «Кварц-Сервис» stay
_SEPARATORS = re.compile(r"\s*[|·•]\s*|\s+[/—–-]\s+|:\s+")
_EDGES = " .,;:!?-–—"
# for comparing only: «Главная» in quotes is still «главная»
_KEY_EDGES = _EDGES + "«»\"'()[]"


def _key(part: str) -> str:
    return " ".join(part.lower().replace("ё", "е").strip(_KEY_EDGES).split())


def meaningful_title(
    title: str | None, domain: str | None = None
) -> str | None:
    """The title without generic parts; None when nothing is left."""
    text = " ".join((title or "").split())
    if not text:
        return None
    site = (domain or "").lower().removeprefix("www.")
    kept: list[str] = []
    for part in _SEPARATORS.split(text):
        part = part.strip(_EDGES)
        key = _key(part)
        if not key or key in _GENERIC:
            continue
        if site and key.removeprefix("www.") == site:
            continue
        if part not in kept:
            kept.append(part)
    return " — ".join(kept) or None

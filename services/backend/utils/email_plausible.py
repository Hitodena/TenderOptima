"""Addresses from supplier sites that are not real mailboxes.

Sites keep template placeholders («email@domain.ru», «your@email.com»)
and scrapers pick up broken punycode («info@xn--80aaf1dfl.xn»). A letter
there bounces and hurts the sending domain, so such rows are dropped.
"""

from __future__ import annotations

import re

_PLACEHOLDER_DOMAINS = {
    "domain.ru",
    "domain.com",
    "domain.by",
    "example.com",
    "example.ru",
    "example.org",
    "site.ru",
    "site.com",
    "yoursite.com",
    "yourdomain.com",
    "mail.example",
    "email.com",
    "test.com",
    "test.ru",
    # site-builder templates («director@vash-domen.ru» on nethouse.ru)
    "vash-domen.ru",
    "vashdomen.ru",
    "ваш-домен.рф",
    "yourcompany.com",
    "company.com",
}
_PLACEHOLDER_LOCALS = {
    "email",
    "your",
    "youremail",
    "yourname",
    "name",
    "user",
    "username",
    "example",
    "test",
}
_ADDRESS_RE = re.compile(r"^[^@\s]+@([^@\s]+\.[^@\s]+)$")
# a TLD is letters (2–24) or punycode «xn--…»
_TLD_RE = re.compile(r"^(?:[a-zа-яё]{2,24}|xn--[a-z0-9-]{2,59})$")
_LABEL_RE = re.compile(r"^(?!-)[a-z0-9а-яё-]{1,63}(?<!-)$")
# files and images that scrapers take for addresses: «logo@2x.png»
_FILE_TLDS = {"png", "jpg", "jpeg", "gif", "svg", "webp", "css", "js"}


def is_plausible_email(address: str) -> bool:
    text = (address or "").strip().lower()
    match = _ADDRESS_RE.match(text)
    if not match:
        return False
    local = text.split("@", 1)[0]
    domain = match.group(1)
    if domain in _PLACEHOLDER_DOMAINS:
        return False
    placeholder_site = domain.startswith(
        ("domain.", "example.", "site.", "email.")
    )
    if local in _PLACEHOLDER_LOCALS and placeholder_site:
        return False
    labels = domain.split(".")
    tld = labels[-1]
    # «xn» alone is a punycode name cut off, not a TLD
    if tld in _FILE_TLDS or tld == "xn" or not _TLD_RE.match(tld):
        return False
    return all(_LABEL_RE.match(label) for label in labels)


def plausible_emails(addresses: list[str]) -> list[str]:
    return [a for a in addresses if is_plausible_email(a)]

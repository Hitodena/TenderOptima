"""Addresses from supplier sites: real ones pass, placeholders and junk not."""

import pytest

from backend.utils.email_plausible import is_plausible_email


@pytest.mark.parametrize(
    "address",
    [
        "sales@tkk-quartz.ru",
        "info@kvarzevoesteklo.ru",
        "lab.quartz@yandex.ru",
        "zakaz2@askell.ru",
        "info@xn--80aaf1dfl.xn--p1ai",
        "почта@пример.рф",
        "tony.sales01@sxetglass.com",
    ],
)
def test_real_addresses_pass(address) -> None:
    assert is_plausible_email(address)


@pytest.mark.parametrize(
    "address",
    [
        "email@domain.ru",
        "info@example.com",
        "your@email.com",
        "info@xn--80aaf1dfl.xn",  # cut punycode, no TLD
        "logo@2x.png",
        "no-at-sign.ru",
        "a@b",
        "a@-bad-.ru",
        "director@vash-domen.ru",  # nethouse.ru template
        "info@ваш-домен.рф",
        "",
    ],
)
def test_placeholders_and_junk_are_dropped(address) -> None:
    assert not is_plausible_email(address)

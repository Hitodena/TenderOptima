"""Seed the admin's global blacklist with sites that are never suppliers.

Media, marketplaces and boards, directories, job and tender sites, social
networks: a letter there goes to the editor or the platform, not to a
producer (owner 2026-12-03). The list lives in the admin («Блэклист»,
global entries) and is kept there; this only fills it once. A domain that
is already listed (by the admin or a user) is left as it is.

Platforms that give a seller its own subdomain with its contacts
(kvarc.deal.by, tiu.ru, satu.kz, pulscen, flagma…) are left out: an entry
drops the subdomains too, and small producers often live only there.

Revision ID: i9s0t1o2p3l4
Revises: h8i9n0e1w2s3
Create Date: 2026-12-03 18:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "i9s0t1o2p3l4"
down_revision: str | Sequence[str] | None = "h8i9n0e1w2s3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOT_SUPPLIERS: list[tuple[str, str]] = [
    # Не поставщик: СМИ
    ("vedomosti.ru", "Не поставщик: СМИ"),
    ("rbc.ru", "Не поставщик: СМИ"),
    ("kommersant.ru", "Не поставщик: СМИ"),
    ("ria.ru", "Не поставщик: СМИ"),
    ("tass.ru", "Не поставщик: СМИ"),
    ("interfax.ru", "Не поставщик: СМИ"),
    ("lenta.ru", "Не поставщик: СМИ"),
    ("gazeta.ru", "Не поставщик: СМИ"),
    ("iz.ru", "Не поставщик: СМИ"),
    ("rg.ru", "Не поставщик: СМИ"),
    ("kp.ru", "Не поставщик: СМИ"),
    ("mk.ru", "Не поставщик: СМИ"),
    ("aif.ru", "Не поставщик: СМИ"),
    ("fontanka.ru", "Не поставщик: СМИ"),
    ("forbes.ru", "Не поставщик: СМИ"),
    ("banki.ru", "Не поставщик: СМИ"),
    ("vc.ru", "Не поставщик: СМИ"),
    ("habr.com", "Не поставщик: СМИ"),
    ("dzen.ru", "Не поставщик: СМИ"),
    ("pikabu.ru", "Не поставщик: СМИ"),
    ("onliner.by", "Не поставщик: СМИ"),
    ("tut.by", "Не поставщик: СМИ"),
    ("belta.by", "Не поставщик: СМИ"),
    ("sb.by", "Не поставщик: СМИ"),
    ("myfin.by", "Не поставщик: СМИ"),
    ("zerkalo.io", "Не поставщик: СМИ"),
    ("nashaniva.com", "Не поставщик: СМИ"),
    ("tengrinews.kz", "Не поставщик: СМИ"),
    ("kapital.kz", "Не поставщик: СМИ"),
    ("expert.ru", "Не поставщик: СМИ"),
    ("regnum.ru", "Не поставщик: СМИ"),
    ("ura.news", "Не поставщик: СМИ"),
    ("secretmag.ru", "Не поставщик: СМИ"),
    ("rb.ru", "Не поставщик: СМИ"),
    ("cnews.ru", "Не поставщик: СМИ"),
    # Не поставщик: соцсети и справочные сайты
    ("wikipedia.org", "Не поставщик: соцсети и справочные сайты"),
    ("youtube.com", "Не поставщик: соцсети и справочные сайты"),
    ("vk.com", "Не поставщик: соцсети и справочные сайты"),
    ("ok.ru", "Не поставщик: соцсети и справочные сайты"),
    ("t.me", "Не поставщик: соцсети и справочные сайты"),
    ("telegram.org", "Не поставщик: соцсети и справочные сайты"),
    ("instagram.com", "Не поставщик: соцсети и справочные сайты"),
    ("facebook.com", "Не поставщик: соцсети и справочные сайты"),
    ("twitter.com", "Не поставщик: соцсети и справочные сайты"),
    ("x.com", "Не поставщик: соцсети и справочные сайты"),
    ("linkedin.com", "Не поставщик: соцсети и справочные сайты"),
    ("rutube.ru", "Не поставщик: соцсети и справочные сайты"),
    ("mail.ru", "Не поставщик: соцсети и справочные сайты"),
    ("yandex.ru", "Не поставщик: соцсети и справочные сайты"),
    ("ya.ru", "Не поставщик: соцсети и справочные сайты"),
    ("google.com", "Не поставщик: соцсети и справочные сайты"),
    ("livejournal.com", "Не поставщик: соцсети и справочные сайты"),
    # Не поставщик: маркетплейс или доска объявлений
    ("ozon.ru", "Не поставщик: маркетплейс или доска объявлений"),
    ("ozon.by", "Не поставщик: маркетплейс или доска объявлений"),
    ("wildberries.ru", "Не поставщик: маркетплейс или доска объявлений"),
    ("wildberries.by", "Не поставщик: маркетплейс или доска объявлений"),
    ("avito.ru", "Не поставщик: маркетплейс или доска объявлений"),
    ("aliexpress.ru", "Не поставщик: маркетплейс или доска объявлений"),
    ("aliexpress.com", "Не поставщик: маркетплейс или доска объявлений"),
    ("alibaba.com", "Не поставщик: маркетплейс или доска объявлений"),
    ("1688.com", "Не поставщик: маркетплейс или доска объявлений"),
    ("made-in-china.com", "Не поставщик: маркетплейс или доска объявлений"),
    ("kufar.by", "Не поставщик: маркетплейс или доска объявлений"),
    ("b2b-postavki.ru", "Не поставщик: маркетплейс или доска объявлений"),
    ("regtorg.ru", "Не поставщик: маркетплейс или доска объявлений"),
    ("promportal.su", "Не поставщик: маркетплейс или доска объявлений"),
    ("unibo.ru", "Не поставщик: маркетплейс или доска объявлений"),
    ("goodsmatrix.ru", "Не поставщик: маркетплейс или доска объявлений"),
    ("metalloprokat.ru", "Не поставщик: маркетплейс или доска объявлений"),
    ("23met.ru", "Не поставщик: маркетплейс или доска объявлений"),
    ("bizorg.su", "Не поставщик: маркетплейс или доска объявлений"),
    ("optlist.ru", "Не поставщик: маркетплейс или доска объявлений"),
    ("tradedir.ru", "Не поставщик: маркетплейс или доска объявлений"),
    # Не поставщик: справочник компаний
    ("2gis.ru", "Не поставщик: справочник компаний"),
    ("2gis.by", "Не поставщик: справочник компаний"),
    ("2gis.kz", "Не поставщик: справочник компаний"),
    ("zoon.ru", "Не поставщик: справочник компаний"),
    ("rusprofile.ru", "Не поставщик: справочник компаний"),
    ("list-org.com", "Не поставщик: справочник компаний"),
    ("checko.ru", "Не поставщик: справочник компаний"),
    ("sbis.ru", "Не поставщик: справочник компаний"),
    ("spark-interfax.ru", "Не поставщик: справочник компаний"),
    ("nalog.ru", "Не поставщик: справочник компаний"),
    ("nalog.gov.ru", "Не поставщик: справочник компаний"),
    ("yell.ru", "Не поставщик: справочник компаний"),
    ("orgpage.ru", "Не поставщик: справочник компаний"),
    ("spravker.ru", "Не поставщик: справочник компаний"),
    ("kompass.com", "Не поставщик: справочник компаний"),
    ("ypages.by", "Не поставщик: справочник компаний"),
    ("egr.gov.by", "Не поставщик: справочник компаний"),
    ("bizly.by", "Не поставщик: справочник компаний"),
    ("companies.rbc.ru", "Не поставщик: справочник компаний"),
    ("zachestnyibiznes.ru", "Не поставщик: справочник компаний"),
    ("audit-it.ru", "Не поставщик: справочник компаний"),
    # Не поставщик: вакансии
    ("hh.ru", "Не поставщик: вакансии"),
    ("rabota.by", "Не поставщик: вакансии"),
    ("superjob.ru", "Не поставщик: вакансии"),
    ("zarplata.ru", "Не поставщик: вакансии"),
    ("trudvsem.ru", "Не поставщик: вакансии"),
    ("rabota.ru", "Не поставщик: вакансии"),
    ("praca.by", "Не поставщик: вакансии"),
    # Не поставщик: закупки и тендеры
    ("zakupki.gov.ru", "Не поставщик: закупки и тендеры"),
    ("icetrade.by", "Не поставщик: закупки и тендеры"),
    ("goszakupki.by", "Не поставщик: закупки и тендеры"),
    ("b2b-center.ru", "Не поставщик: закупки и тендеры"),
    ("tenderguru.ru", "Не поставщик: закупки и тендеры"),
    ("rostender.info", "Не поставщик: закупки и тендеры"),
]


def upgrade() -> None:
    insert = sa.text(
        "INSERT INTO blacklisted_domains (id, domain, reason, is_global) "
        "VALUES (gen_random_uuid(), :domain, :reason, TRUE) "
        "ON CONFLICT (domain) DO NOTHING"
    )
    for domain, reason in NOT_SUPPLIERS:
        op.execute(insert.bindparams(domain=domain, reason=reason))


def downgrade() -> None:
    delete = sa.text(
        "DELETE FROM blacklisted_domains "
        "WHERE domain = :domain AND reason = :reason AND is_global"
    )
    for domain, reason in NOT_SUPPLIERS:
        op.execute(delete.bindparams(domain=domain, reason=reason))

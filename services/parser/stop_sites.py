"""Sites that are never suppliers: they are dropped before contacts are
collected (owner 2026-12-03: news, boards and site builders in the list
make the service look unprofessional).

Only sites that can never be the supplier itself are listed: media,
marketplaces and boards, directories, job sites, tenders, social networks.
A letter there goes to the editor or the platform, not to a producer.

Site builders host real shops on their subdomains (shop.nethouse.ru), so
for them only the builder's own site is dropped, never a subdomain.
"""

# the site and all its subdomains
STOP_SITES: frozenset[str] = frozenset(
    {
        # media and news
        "vedomosti.ru",
        "rbc.ru",
        "kommersant.ru",
        "ria.ru",
        "tass.ru",
        "interfax.ru",
        "lenta.ru",
        "gazeta.ru",
        "iz.ru",
        "rg.ru",
        "kp.ru",
        "mk.ru",
        "aif.ru",
        "fontanka.ru",
        "forbes.ru",
        "banki.ru",
        "vc.ru",
        "habr.com",
        "dzen.ru",
        "pikabu.ru",
        "onliner.by",
        "tut.by",
        "belta.by",
        "sb.by",
        "myfin.by",
        "zerkalo.io",
        "nashaniva.com",
        "tengrinews.kz",
        "kapital.kz",
        "expert.ru",
        "regnum.ru",
        "ura.news",
        "secretmag.ru",
        "rb.ru",
        "cnews.ru",
        # social networks, video, reference
        "wikipedia.org",
        "youtube.com",
        "vk.com",
        "ok.ru",
        "t.me",
        "telegram.org",
        "instagram.com",
        "facebook.com",
        "twitter.com",
        "x.com",
        "linkedin.com",
        "rutube.ru",
        "mail.ru",
        "yandex.ru",
        "ya.ru",
        "google.com",
        "livejournal.com",
        # marketplaces, boards, B2B aggregators
        "ozon.ru",
        "ozon.by",
        "wildberries.ru",
        "wildberries.by",
        "avito.ru",
        "aliexpress.ru",
        "aliexpress.com",
        "alibaba.com",
        "1688.com",
        "made-in-china.com",
        "kufar.by",
        "deal.by",
        "satu.kz",
        "tiu.ru",
        "prom.ua",
        "all.biz",
        "pulscen.ru",
        "pulscen.by",
        "flagma.ru",
        "flagma.by",
        "flagma.kz",
        "blizko.ru",
        "b2b-postavki.ru",
        "regtorg.ru",
        "promportal.su",
        "tiu.by",
        "unibo.ru",
        "goodsmatrix.ru",
        "metalloprokat.ru",
        "23met.ru",
        "isell.by",
        "bizorg.su",
        "optlist.ru",
        "tradedir.ru",
        # directories and company registries
        "2gis.ru",
        "2gis.by",
        "2gis.kz",
        "zoon.ru",
        "rusprofile.ru",
        "list-org.com",
        "checko.ru",
        "sbis.ru",
        "spark-interfax.ru",
        "nalog.ru",
        "nalog.gov.ru",
        "yell.ru",
        "orgpage.ru",
        "spravker.ru",
        "kompass.com",
        "ypages.by",
        "egr.gov.by",
        "bizly.by",
        "companies.rbc.ru",
        "zachestnyibiznes.ru",
        "audit-it.ru",
        # job sites
        "hh.ru",
        "rabota.by",
        "superjob.ru",
        "zarplata.ru",
        "trudvsem.ru",
        "rabota.ru",
        "praca.by",
        # tenders and procurement
        "zakupki.gov.ru",
        "icetrade.by",
        "goszakupki.by",
        "b2b-center.ru",
        "tenderguru.ru",
        "rostender.info",
        "tenderoptima.online",
        "tenderoptima.by",
    }
)

# only the builder's own site; shops on its subdomains stay
SITE_BUILDERS: frozenset[str] = frozenset(
    {
        "nethouse.ru",
        "tilda.ru",
        "tilda.cc",
        "tilda.ws",
        "wix.com",
        "wixsite.com",
        "ucoz.ru",
        "ukit.com",
        "flexbe.ru",
        "insales.ru",
        "ecwid.com",
        "wordpress.com",
        "narod.ru",
        "jimdo.com",
        "megagroup.ru",
        "setup.ru",
        "1c-umi.ru",
        "a5.ru",
        "craftum.com",
    }
)


def is_stop_site(host: str) -> bool:
    """A site that is never a supplier (see the module docstring)."""
    clean = (host or "").strip().lower()
    clean = clean.split("://", 1)[-1].split("/")[0].removeprefix("www.")
    if not clean:
        return False
    if clean in SITE_BUILDERS:
        return True
    labels = clean.split(".")
    return any(
        ".".join(labels[i:]) in STOP_SITES for i in range(len(labels) - 1)
    )

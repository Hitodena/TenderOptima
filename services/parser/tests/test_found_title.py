"""The parser keeps the title of the page Yandex found."""

from yandex_parser import parse_yandex_xml

XML = """<?xml version="1.0" encoding="utf-8"?>
<yandexsearch><response><results><grouping>
<group><categ attr="d" name="www.tkk-quartz.ru"/>
<doc><url>https://tkk-quartz.ru/tubes</url>
<title>Трубки <hlword>кварцевые</hlword> — купить</title>
<passages><passage>Трубки из <hlword>кварцевого</hlword> стекла</passage></passages>
</doc></group>
<group><categ attr="d" name="no-title.ru"/><doc><url>https://no-title.ru</url></doc></group>
</grouping></results></response></yandexsearch>"""


def test_found_title_and_text() -> None:
    first, second = parse_yandex_xml(XML)
    assert first == {
        "domain": "tkk-quartz.ru",
        "description": "Трубки из кварцевого стекла",
        "found_title": "Трубки кварцевые — купить",
    }
    assert second["found_title"] is None
    assert second["description"] is None

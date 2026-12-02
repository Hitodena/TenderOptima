"""Positions from the buyer's Excel: every case the buyer's files bring."""

from __future__ import annotations

import io

import openpyxl
import pytest

from backend.utils.positions_import import (
    PositionsImportError,
    positions_from_csv,
    positions_from_rows,
    positions_from_xlsx,
)


def xlsx(rows, *, hidden_rows=(), extra_sheet=False, formulas=None) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Спецификация"
    for row in rows:
        ws.append(row)
    for r in hidden_rows:
        ws.row_dimensions[r].hidden = True
    for coord, formula in (formulas or {}).items():
        ws[coord] = formula
    if extra_sheet:
        wb.create_sheet("Пусто")
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


HEADER = ["№", "Наименование", "Ед. изм.", "Кол-во", "Цена за ед.", "Сумма"]


def test_the_usual_specification() -> None:
    r = positions_from_xlsx(
        xlsx(
            [
                HEADER,
                [1, "Короб 400×300×300 Т-23", "шт", 1000, None, None],
                [2, "Плёнка стрейч 500 мм", "рулон", 50, None, None],
            ]
        )
    )
    assert [(p.name, p.quantity, p.unit) for p in r.positions] == [
        ("Короб 400×300×300 Т-23", 1000.0, "шт"),
        ("Плёнка стрейч 500 мм", 50.0, "рулон"),
    ]
    assert r.positions[0].row == 2
    assert r.warnings == []


def test_price_per_unit_column_is_not_the_unit() -> None:
    # «Цена за ед.» stands before «Ед. изм.» here
    rows = [
        ["Наименование", "Цена за ед.", "Количество", "Ед. изм."],
        ["Скотч 48 мм", None, 200, "шт"],
    ]
    p = positions_from_rows(rows).positions[0]
    assert (p.quantity, p.unit) == (200.0, "шт")


def test_header_below_a_title_block() -> None:
    rows = [
        ["ООО «Ромашка»"],
        ["Заявка на закупку от 01.12.2026"],
        [],
        ["Наименование товара", "Количество"],
        ["Гофрокороб", "1 500"],
    ]
    r = positions_from_rows(rows)
    assert r.positions[0].name == "Гофрокороб"
    assert r.positions[0].quantity == 1500.0
    assert r.positions[0].row == 5


def test_totals_numbering_and_empty_rows_are_skipped() -> None:
    rows = [
        ["Наименование", "Кол-во"],
        ["Короб", 10],
        [None, None],
        ["123", 5],
        ["Итого:", 10],
        ["В том числе НДС", None],
    ]
    assert [p.name for p in positions_from_rows(rows).positions] == ["Короб"]


def test_quantity_and_unit_in_one_cell() -> None:
    rows = [["Наименование", "Количество"], ["Плёнка", "1000 м2"]]
    p = positions_from_rows(rows).positions[0]
    assert (p.quantity, p.unit) == (1000.0, "м2")


def test_a_quantity_that_is_not_a_number_is_reported_not_guessed() -> None:
    rows = [["Наименование", "Количество"], ["Плёнка", "по запросу"]]
    r = positions_from_rows(rows)
    assert r.positions[0].quantity is None
    assert any("Строка 2" in w for w in r.warnings)


def test_no_quantity_column_is_said() -> None:
    r = positions_from_rows([["Наименование"], ["Короб"]])
    assert r.positions[0].quantity is None
    assert any("Количество" in w for w in r.warnings)


def test_characteristics_go_under_the_name() -> None:
    rows = [
        ["Наименование", "Технические характеристики", "Кол-во"],
        ["Короб", "Т-23, бурый, 400×300×300", 100],
    ]
    p = positions_from_rows(rows).positions[0]
    assert p.name == "Короб"
    assert p.details == "Т-23, бурый, 400×300×300"


def test_no_header_is_refused_with_a_hint() -> None:
    with pytest.raises(PositionsImportError, match="Наименование"):
        positions_from_rows([["Короб", 10], ["Скотч", 5]])


def test_hidden_rows_and_several_sheets() -> None:
    data = xlsx(
        [HEADER, [1, "Короб", "шт", 10], [2, "Скрытый", "шт", 5]],
        hidden_rows=[3],
        extra_sheet=True,
    )
    r = positions_from_xlsx(data)
    assert [p.name for p in r.positions] == ["Короб"]
    assert any("несколько листов" in w for w in r.warnings)
    assert any("Скрытые" in w for w in r.warnings)


def test_a_formula_quantity_without_a_saved_value_is_computed() -> None:
    data = xlsx(
        [["Наименование", "Кол-во"], ["Короб", None]],
        formulas={"B2": "=20*5"},
    )
    assert positions_from_xlsx(data).positions[0].quantity == 100.0


def test_not_an_excel_file() -> None:
    with pytest.raises(PositionsImportError, match="не открывается"):
        positions_from_xlsx(b"not a zip")


def test_csv_in_windows_1251_with_semicolons() -> None:
    data = "Наименование;Кол-во;Ед.\nКороб;100;шт\n".encode("cp1251")
    p = positions_from_csv(data).positions[0]
    assert (p.name, p.quantity, p.unit) == ("Короб", 100.0, "шт")

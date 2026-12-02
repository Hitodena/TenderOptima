"""Positions of a request from the buyer's Excel: name · quantity · unit.

The buyer checks every row before it goes anywhere: this only proposes.
Nothing is guessed — a row without a name is skipped, a quantity that is
not a number stays empty and is reported. Totals rows («Итого») and
numbering-only rows are skipped. Formulas without a saved value are
computed where possible (``utils.xlsx_formula``).
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass, field

_NAME_HEADERS = (
    "наименование",
    "номенклатура",
    "товар",
    "продукция",
    "позиция",
    "описание",
    "название",
    "предмет",
    "name",
    "item",
    "description",
    "product",
)
_QTY_HEADERS = (
    "кол-во",
    "кол.",
    "количество",
    "колич",
    "объем",
    "объём",
    "qty",
    "quantity",
)
_UNIT_HEADERS = (
    "ед. изм",
    "ед.изм",
    "единица",
    "ед изм",
    "ед.",
    "unit",
    "uom",
)
_DETAILS_HEADERS = (
    "характеристик",
    "параметр",
    "техническ",
    "специфик",
    "описание",
    "требован",
)
# «Цена за ед.», «Сумма» are never the unit or the quantity column
_MONEY_HEADER_RE = re.compile(
    r"цен|стоим|сумм|price|cost|amount", re.IGNORECASE
)
_SKIP_NAME_RE = re.compile(
    r"^\s*(итого|всего|в том числе|ндс|total|subtotal)\b", re.IGNORECASE
)
_NUMBER_RE = re.compile(r"^-?\d[\d\s ]*(?:[.,]\d+)?$")
_QTY_WITH_UNIT_RE = re.compile(
    r"^\s*(?P<n>\d[\d\s ]*(?:[.,]\d+)?)\s*"
    r"(?P<u>[A-Za-zА-Яа-яёЁ][A-Za-zА-Яа-яёЁ0-9²³./ ]{0,11})\s*$"
)
_HEADER_SCAN_ROWS = 15
MAX_ROWS = 500  # rows read from a sheet; a bigger list is cut and reported


@dataclass
class ImportedPosition:
    row: int  # row number in the sheet, for the buyer to find it
    name: str
    quantity: float | None = None
    unit: str | None = None
    # «Характеристики» next to the name: goes under it, never into the title
    details: str | None = None


@dataclass
class PositionsImport:
    sheet: str
    positions: list[ImportedPosition] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class PositionsImportError(ValueError):
    """The file cannot give a list of positions (said to the buyer as is)."""


def _text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return " ".join(str(value).split())


def _number(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = _text(value)
    if not text or not _NUMBER_RE.match(text):
        return None
    return float(text.replace(" ", "").replace(" ", "").replace(",", "."))


def _matches(cell: str, headers: tuple[str, ...]) -> bool:
    low = cell.lower().replace("ё", "е")
    return any(h.replace("ё", "е") in low for h in headers)


@dataclass(frozen=True)
class _Header:
    row: int
    name: int
    qty: int | None
    unit: int | None
    details: int | None


def _find_header(rows: list[list[object]]) -> _Header | None:
    """The header row and its columns, or None."""
    for r_idx, row in enumerate(rows[:_HEADER_SCAN_ROWS]):
        cells = [_text(v) for v in row]

        def first(headers, taken, cells=cells):
            return next(
                (
                    i
                    for i, c in enumerate(cells)
                    if c
                    and i not in taken
                    and not _MONEY_HEADER_RE.search(c)
                    and _matches(c, headers)
                ),
                None,
            )

        # «Наименование» wins over «Описание» for the name
        name_col = first(
            tuple(
                h
                for h in _NAME_HEADERS
                if h not in ("описание", "description")
            ),
            set(),
        )
        if name_col is None:
            name_col = first(_NAME_HEADERS, set())
        if name_col is None:
            continue
        qty_col = first(_QTY_HEADERS, {name_col})
        unit_col = first(_UNIT_HEADERS, {name_col, qty_col})
        details_col = first(_DETAILS_HEADERS, {name_col, qty_col, unit_col})
        return _Header(r_idx, name_col, qty_col, unit_col, details_col)
    return None


def positions_from_rows(
    rows: list[list[object]], sheet: str = ""
) -> PositionsImport:
    """The list from plain sheet rows (first row = row 1 of the sheet)."""
    result = PositionsImport(sheet=sheet)
    header = _find_header(rows)
    if header is None:
        raise PositionsImportError(
            "Не нашли столбец с названиями позиций. Добавьте строку заголовков: "
            "«Наименование», «Количество», «Ед. изм.»"
        )
    h_row, name_col, qty_col, unit_col = (
        header.row,
        header.name,
        header.qty,
        header.unit,
    )
    if qty_col is None:
        result.warnings.append(
            "Нет столбца «Количество» — количество укажите сами"
        )
    data_rows = [r for r in rows[h_row + 1 :] if any(_text(v) for v in r)]
    if len(data_rows) > MAX_ROWS:
        result.warnings.append(f"Прочитаны первые {MAX_ROWS} строк")

    for r_idx in range(h_row + 1, min(len(rows), h_row + 1 + MAX_ROWS)):
        row = rows[r_idx]

        def get(col: int | None, row: list[object] = row) -> object:
            return row[col] if col is not None and col < len(row) else None

        name = _text(get(name_col))
        if not name or _NUMBER_RE.match(name) or _SKIP_NAME_RE.match(name):
            continue
        pos = ImportedPosition(row=r_idx + 1, name=name)
        raw_qty = get(qty_col)
        pos.quantity = _number(raw_qty)
        unit = _text(get(unit_col)) or None
        if pos.quantity is None and _text(raw_qty):
            # «1000 шт» in one cell
            m = _QTY_WITH_UNIT_RE.match(_text(raw_qty))
            if m:
                pos.quantity = _number(m.group("n"))
                unit = unit or m.group("u").strip()
        pos.unit = unit
        pos.details = _text(get(header.details)) or None
        if pos.quantity is None and qty_col is not None:
            result.warnings.append(
                f"Строка {pos.row}: количество не число — укажите сами"
            )
        elif pos.quantity is not None and pos.quantity <= 0:
            result.warnings.append(
                f"Строка {pos.row}: количество {_text(raw_qty)} — проверьте"
            )
        result.positions.append(pos)

    if not result.positions:
        raise PositionsImportError("Под заголовком нет ни одной позиции")
    return result


def positions_from_xlsx(data: bytes) -> PositionsImport:
    """The first sheet that has a header with names; hidden rows skipped."""
    import openpyxl

    from backend.utils.xlsx_formula import evaluate_sheet

    try:
        values_wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True)
        formulas_wb = openpyxl.load_workbook(io.BytesIO(data), data_only=False)
    except Exception as exc:  # noqa: BLE001 — any broken file is the same to the buyer
        raise PositionsImportError(
            "Файл не открывается как Excel (.xlsx)"
        ) from exc

    errors: list[str] = []
    for ws in values_wb.worksheets:
        if ws.sheet_state != "visible":
            continue
        fws = formulas_wb[ws.title]
        formulas: dict[tuple[int, int], str] = {}
        plain: dict[tuple[int, int], object] = {}
        last_row = min(ws.max_row or 0, MAX_ROWS + _HEADER_SCAN_ROWS + 1)
        for row in fws.iter_rows(max_row=last_row):
            for cell in row:
                if cell.data_type == "f":
                    formulas[(cell.row, cell.column)] = str(cell.value)
                elif cell.value is not None:
                    plain[(cell.row, cell.column)] = cell.value
        computed = evaluate_sheet(formulas, plain) if formulas else {}
        rows: list[list[object]] = []
        hidden: set[int] = {
            idx for idx, dim in ws.row_dimensions.items() if dim.hidden
        }
        for row in ws.iter_rows(max_row=last_row):
            r = row[0].row if row else len(rows) + 1
            if r in hidden:
                rows.append([])
                continue
            line: list[object] = []
            for cell in row:
                value = cell.value
                if value is None and (cell.row, cell.column) in computed:
                    value = computed[(cell.row, cell.column)]
                line.append(value)
            rows.append(line)
        try:
            result = positions_from_rows(rows, sheet=ws.title)
        except PositionsImportError as exc:
            errors.append(str(exc))
            continue
        visible = [
            w for w in values_wb.worksheets if w.sheet_state == "visible"
        ]
        if len(visible) > 1:
            result.warnings.insert(
                0, f"В файле несколько листов — взят лист «{ws.title}»"
            )
        if hidden:
            result.warnings.append("Скрытые строки пропущены")
        if (ws.max_row or 0) > last_row:
            result.warnings.append(f"Прочитаны первые {MAX_ROWS} строк")
        return result
    raise PositionsImportError(errors[0] if errors else "В файле нет данных")


def positions_from_csv(data: bytes) -> PositionsImport:
    import csv

    for encoding in ("utf-8-sig", "cp1251"):
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise PositionsImportError("Не удалось прочитать CSV")
    dialect = (
        csv.Sniffer().sniff(text[:2000], delimiters=";,\t")
        if text.strip()
        else csv.excel
    )
    rows = [list(r) for r in csv.reader(io.StringIO(text), dialect)]
    return positions_from_rows(rows, sheet="CSV")

"""Write one sheet of plain values to `.xlsx` (AD-10). Knows nothing about jobs or exports."""

from collections.abc import Iterable, Sequence
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook

DATE_FORMAT = "dd.mm.yyyy"


def write_sheet(sheet_name: str, headers: Sequence[str], rows: Iterable[Sequence[object]]) -> bytes:
    """A workbook with one sheet: a header row, then one row per item of `rows`.

    A cell value is None (empty), text, a date or a number. Text is always stored as a
    string, so text starting with «=» never becomes a formula. Dates get `dd.mm.yyyy`.
    """
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = sheet_name
    for column, header in enumerate(headers, start=1):
        _set(sheet.cell(row=1, column=column), header)
    for row_number, values in enumerate(rows, start=2):
        for column, value in enumerate(values, start=1):
            if value is not None:
                _set(sheet.cell(row=row_number, column=column), value)
    stream = BytesIO()
    workbook.save(stream)
    return stream.getvalue()


def _set(cell, value: object) -> None:
    if isinstance(value, str):
        cell.value = value
        cell.data_type = "s"  # openpyxl reads a leading «=» as a formula; never (AD-10)
    elif isinstance(value, date) and not isinstance(value, datetime):
        cell.value = value
        cell.number_format = DATE_FORMAT
    elif isinstance(value, Decimal | int) and not isinstance(value, bool):
        cell.value = value
    else:
        raise TypeError(f"unsupported cell value: {type(value).__name__}")

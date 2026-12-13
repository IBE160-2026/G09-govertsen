"""Write plain values to `.xlsx` sheets (AD-10). Knows nothing about jobs or exports."""

from collections.abc import Iterable, Sequence
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook

DATE_FORMAT = "dd.mm.yyyy"


def write_table(sheet, headers: Sequence[str], rows: Iterable[Sequence[object]]) -> int:
    """Write a header row, then one row per item of `rows`. Returns the number of rows.

    A cell value is None (empty), text, a date or a number. Text is always stored as a
    string, so text starting with «=» never becomes a formula. Dates get `dd.mm.yyyy`.
    """
    for column, header in enumerate(headers, start=1):
        set_cell(sheet.cell(row=1, column=column), header)
    count = 0
    for row_number, values in enumerate(rows, start=2):
        for column, value in enumerate(values, start=1):
            if value is not None:
                set_cell(sheet.cell(row=row_number, column=column), value)
        count += 1
    return count


def workbook_bytes(workbook: Workbook) -> bytes:
    stream = BytesIO()
    workbook.save(stream)
    return stream.getvalue()


def set_cell(cell, value: object) -> None:
    """Store one plain value in `cell`: text as a string, never a formula (AD-10)."""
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

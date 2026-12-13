"""AD-10, FR-7: the table writer stores text as text, dates as dates and numbers as numbers."""

import zipfile
from datetime import date
from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import Workbook, load_workbook

from pts.excel.writer import workbook_bytes, write_table


def write_sheet(sheet_name, headers, rows) -> bytes:
    workbook = Workbook()
    workbook.active.title = sheet_name
    write_table(workbook.active, headers, rows)
    return workbook_bytes(workbook)


def test_ad10_text_starting_with_equals_is_a_string_not_a_formula():
    content = write_sheet("Jobber", ["A", "B"], [["=SUM(A1)", "=1+1"]])
    sheet = load_workbook(BytesIO(content))["Jobber"]
    assert [(cell.value, cell.data_type) for cell in sheet[2]] == [
        ("=SUM(A1)", "s"),
        ("=1+1", "s"),
    ]
    xml = zipfile.ZipFile(BytesIO(content)).read("xl/worksheets/sheet1.xml")
    assert b"<f>" not in xml


def test_dates_are_date_cells_shown_dd_mm_yyyy_and_numbers_are_numbers():
    content = write_sheet(
        "Jobber",
        ["Dato", "Vekt", "Rom", "Tom"],
        [[date(2026, 11, 18), Decimal("42.5"), "0101", None]],
    )
    sheet = load_workbook(BytesIO(content))["Jobber"]
    day, weight, room, empty = sheet[2]
    assert day.is_date and day.value.date() == date(2026, 11, 18)
    assert day.number_format == "dd.mm.yyyy"
    assert weight.data_type == "n" and weight.value == 42.5
    assert (room.value, room.data_type) == ("0101", "s")
    assert empty.value is None
    assert [cell.value for cell in sheet[1]] == ["Dato", "Vekt", "Rom", "Tom"]


@pytest.mark.parametrize("value", [True, 1.5, object()])
def test_unsupported_values_are_refused(value):
    with pytest.raises(TypeError):
        write_sheet("Jobber", ["A"], [[value]])

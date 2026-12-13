"""FR-12, AD-1, AD-10, AD-13: the safe reader and the file checks F1, F2, F4 and F3."""

import time
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import openpyxl
import pytest
from defusedxml import EntitiesForbidden
from openpyxl.xml.functions import fromstring

import pts.excel.reader as reader_module
from pts.domain.cells import EMPTY_CELL, CellKind, RawCell, is_blank
from pts.domain.exports import export_row
from pts.domain.fields import FILE_FIELDS
from pts.domain.file_checks import (
    DIFFERING_EXPORT_IDS,
    F1,
    F2,
    F3,
    F4,
    MACRO,
    MAX_FILE_BYTES,
    MAX_JOB_ROWS,
    MAX_UNCOMPRESSED_BYTES,
    MISSING_COLUMN,
    MISSING_EXPORT_ID,
    MISSING_SHEET,
    NO_JOB_ROWS,
    NOT_XLSX,
    TOO_BIG,
    TOO_BIG_UNCOMPRESSED,
    TOO_MANY_ROWS,
    UNREADABLE,
    FileProblem,
)
from pts.excel.reader import SupplierFileContent, read_supplier_file
from pts.excel.supplier_file import supplier_file

EXPORT_ID = "EXP-20261120-0003"
MACRO_CONTENT_TYPES = (
    b'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/'
    b'content-types"><Override PartName="/xl/workbook.xml" ContentType="application/'
    b'vnd.ms-excel.sheet.macroEnabled.main+xml"/></Types>'
)


def problems(result) -> list[tuple[str, str, dict]]:
    assert isinstance(result, list), result
    return [(problem.rule, problem.code, problem.values) for problem in result]


@pytest.fixture
def no_parsing(monkeypatch):
    """Fails the test if the workbook is parsed."""

    def refuse(*args, **kwargs):
        raise AssertionError("parsed")

    monkeypatch.setattr(reader_module, "load_workbook", refuse)


def test_accepted_valid_file_has_typed_raw_cells_per_row(xlsx_files):
    result = read_supplier_file("valid.xlsx", xlsx_files.example("valid.xlsx"))
    assert isinstance(result, SupplierFileContent)
    assert result.export_id == EXPORT_ID
    assert [row.row_number for row in result.rows] == [2, 3, 4, 5, 6, 7]
    first = result.rows[0].cells
    assert set(first) == {spec.key for spec in FILE_FIELDS}
    assert first["job_id"] == RawCell(CellKind.TEXT, "PTS-0001")
    assert first["room"] == RawCell(CellKind.TEXT, "0101")  # leading zero kept
    assert first["weight"] == RawCell(CellKind.NUMBER, Decimal("125.5"))
    assert first["due_date"] == RawCell(CellKind.DATE, datetime(2026, 12, 4))
    assert first["blasted"] == EMPTY_CELL


# F1 -------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["valid.csv", "valid.xls", "valid", "valid.xlsx.txt"])
def test_f1_name_not_ending_xlsx(xlsx_files, name):
    result = read_supplier_file(name, xlsx_files.example("valid.xlsx"))
    assert problems(result) == [(F1, NOT_XLSX, {})]


def test_f1_upper_case_suffix_is_accepted(xlsx_files):
    assert isinstance(
        read_supplier_file("VALID.XLSX", xlsx_files.example("valid.xlsx")), SupplierFileContent
    )


def test_f1_csv_example_file(xlsx_files):
    result = read_supplier_file("not-xlsx.csv", xlsx_files.example("not-xlsx.csv"))
    assert problems(result) == [(F1, NOT_XLSX, {})]


def test_f1_bytes_that_are_not_a_zip(no_parsing):
    assert problems(read_supplier_file("x.xlsx", b"Eksport-ID;Jobb-ID\n")) == [(F1, NOT_XLSX, {})]
    assert problems(read_supplier_file("x.xlsx", b"")) == [(F1, NOT_XLSX, {})]


def test_f1_zip_that_openpyxl_cannot_open():
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("readme.txt", "no workbook")
    assert problems(read_supplier_file("x.xlsx", stream.getvalue())) == [(F1, UNREADABLE, {})]


def test_f1_broken_sheet_xml_is_unreadable(xlsx_files):
    data = xlsx_files.with_members(
        xlsx_files.example("valid.xlsx"), {"xl/worksheets/sheet2.xml": b"<worksheet><broken"}
    )
    assert problems(read_supplier_file("x.xlsx", data)) == [(F1, UNREADABLE, {})]


def test_f1_xml_entities_are_refused_by_defusedxml(xlsx_files):
    bomb = (
        b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaaaaaaaa">'
        b'<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">]><workbook>&b;</workbook>'
    )
    with pytest.raises(EntitiesForbidden):  # openpyxl parses through defusedxml
        fromstring(bomb)
    data = xlsx_files.with_members(xlsx_files.example("valid.xlsx"), {"xl/workbook.xml": bomb})
    assert problems(read_supplier_file("x.xlsx", data)) == [(F1, UNREADABLE, {})]


def test_ad10_defusedxml_is_active():
    assert openpyxl.xml.DEFUSEDXML is True


def test_f1_over_5_mb_is_refused_before_parsing(no_parsing):
    result = read_supplier_file("x.xlsx", b"PK" + b"\0" * MAX_FILE_BYTES)
    assert problems(result) == [(F1, TOO_BIG, {"limit_mb": 5})]


def test_f1_exactly_5_mb_is_not_too_big(no_parsing):
    result = read_supplier_file("x.xlsx", b"\0" * MAX_FILE_BYTES)
    assert problems(result) == [(F1, NOT_XLSX, {})]


def test_f1_zip_bomb_over_50_mb_unpacked_is_refused_before_parsing(no_parsing):
    stream = BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        archive.writestr("xl/worksheets/sheet1.xml", b"\0" * (MAX_UNCOMPRESSED_BYTES + 1))
    data = stream.getvalue()
    assert len(data) < MAX_FILE_BYTES
    result = read_supplier_file("x.xlsx", data)
    assert problems(result) == [(F1, TOO_BIG_UNCOMPRESSED, {"limit_mb": 50})]


@pytest.mark.parametrize("name", ["x.xlsx", "x.xlsm"])
def test_f1_vba_project_whatever_the_name(xlsx_files, no_parsing, name):
    data = xlsx_files.with_members(xlsx_files.example("valid.xlsx"), {"xl/vbaProject.bin": b"x"})
    assert problems(read_supplier_file(name, data)) == [(F1, MACRO, {})]


def test_f1_macro_enabled_content_type(xlsx_files, no_parsing):
    data = xlsx_files.with_members(
        xlsx_files.example("valid.xlsx"), {"[Content_Types].xml": MACRO_CONTENT_TYPES}
    )
    assert problems(read_supplier_file("x.xlsx", data)) == [(F1, MACRO, {})]


def test_f1_excel_4_macro_sheet(xlsx_files, no_parsing):
    data = xlsx_files.with_members(
        xlsx_files.example("valid.xlsx"), {"xl/macrosheets/sheet1.xml": b"<x/>"}
    )
    assert problems(read_supplier_file("x.xlsx", data)) == [(F1, MACRO, {})]


def test_f1_more_than_500_job_rows_and_reading_stops_at_row_501(xlsx_files, monkeypatch):
    rows = [xlsx_files.job_row(f"PTS-{n:04d}") for n in range(1, MAX_JOB_ROWS + 11)]
    data = xlsx_files.workbook(rows)
    calls = []
    original = reader_module.raw_cell
    monkeypatch.setattr(reader_module, "raw_cell", lambda cell: calls.append(1) or original(cell))
    result = read_supplier_file("x.xlsx", data)
    assert problems(result) == [(F1, TOO_MANY_ROWS, {"limit": 500})]
    assert len(calls) == (MAX_JOB_ROWS + 1) * len(FILE_FIELDS)


def test_f1_500_job_rows_and_blank_rows_are_accepted(xlsx_files):
    rows = [xlsx_files.job_row(f"PTS-{n:04d}") for n in range(1, MAX_JOB_ROWS + 1)]
    rows.insert(3, [None] * len(FILE_FIELDS))
    rows.insert(7, ["  "] * len(FILE_FIELDS))
    result = read_supplier_file("x.xlsx", xlsx_files.workbook(rows))
    assert isinstance(result, SupplierFileContent)
    assert len(result.rows) == MAX_JOB_ROWS
    assert [row.row_number for row in result.rows[:5]] == [2, 3, 4, 6, 7]  # Excel row numbers


def test_f1_too_many_rows_comes_before_f2(xlsx_files):
    headers = ["Annet" if label == "Sveiset" else label for label in xlsx_files.headers]
    rows = [xlsx_files.job_row(f"PTS-{n:04d}") for n in range(1, MAX_JOB_ROWS + 2)]
    result = read_supplier_file("x.xlsx", xlsx_files.workbook(rows, headers))
    assert problems(result) == [(F1, TOO_MANY_ROWS, {"limit": 500})]


# F2 and F3 together -------------------------------------------------------------------


def test_f2_and_f3_wrong_template_example(xlsx_files):
    result = read_supplier_file("wrong-template.xlsx", xlsx_files.example("wrong-template.xlsx"))
    assert problems(result) == [
        (F2, MISSING_COLUMN, {"column": "Sveiset"}),
        (F3, MISSING_EXPORT_ID, {}),
    ]


def test_f2_alone_stops_checking(xlsx_files):
    def rename(sheet):
        sheet["K1"].value = "Sveist"

    data = xlsx_files.edit(xlsx_files.example("valid.xlsx"), rename)
    assert problems(read_supplier_file("x.xlsx", data)) == [
        (F2, MISSING_COLUMN, {"column": "Sveiset"})
    ]


def test_f2_missing_export_id_column_also_reports_f3(xlsx_files):
    headers = ["Eksport" if label == "Eksport-ID" else label for label in xlsx_files.headers]
    result = read_supplier_file("x.xlsx", xlsx_files.workbook([xlsx_files.job_row()], headers))
    assert problems(result) == [
        (F2, MISSING_COLUMN, {"column": "Eksport-ID"}),
        (F3, MISSING_EXPORT_ID, {}),
    ]


def test_f2_every_missing_column_in_file_order(xlsx_files):
    headers = [
        f"{label} (ny)" if label in ("Rom", "Malt") else label for label in xlsx_files.headers
    ]
    result = read_supplier_file("x.xlsx", xlsx_files.workbook([xlsx_files.job_row()], headers))
    assert problems(result) == [
        (F2, MISSING_COLUMN, {"column": "Rom"}),
        (F2, MISSING_COLUMN, {"column": "Malt"}),
    ]


def test_f2_no_sheet_jobber(xlsx_files):
    data = xlsx_files.workbook([xlsx_files.job_row()], sheet="Jobber2")
    assert problems(read_supplier_file("x.xlsx", data)) == [
        (F2, MISSING_SHEET, {"sheet": "Jobber"})
    ]


def test_ad6_columns_found_by_stripped_header_in_any_order_extra_columns_ignored(xlsx_files):
    headers = [*reversed(xlsx_files.headers), "Notat"]
    headers[0] = f"  {headers[0]} "
    row = [*reversed(xlsx_files.job_row(room="0102")), "ekstra"]
    result = read_supplier_file("x.xlsx", xlsx_files.workbook([row], headers))
    assert isinstance(result, SupplierFileContent)
    assert result.rows[0].cells["room"] == RawCell(CellKind.TEXT, "0102")
    assert "Notat" not in result.rows[0].cells


# F4 -------------------------------------------------------------------------------------


def test_f4_empty_example_file(xlsx_files):
    result = read_supplier_file("empty.xlsx", xlsx_files.example("empty.xlsx"))
    assert problems(result) == [(F4, NO_JOB_ROWS, {})]


def test_f4_only_fully_blank_rows(xlsx_files):
    rows = [[None] * len(FILE_FIELDS), [" ", "\t", *([None] * (len(FILE_FIELDS) - 2))]]
    assert problems(read_supplier_file("x.xlsx", xlsx_files.workbook(rows))) == [
        (F4, NO_JOB_ROWS, {})
    ]


def test_f4_comes_before_f3(xlsx_files):
    """No rows, so no Export ID: F4 alone."""
    assert problems(read_supplier_file("x.xlsx", xlsx_files.workbook([]))) == [
        (F4, NO_JOB_ROWS, {})
    ]


# F3 -------------------------------------------------------------------------------------


def test_f3_differing_export_ids_names_both(xlsx_files):
    rows = [
        xlsx_files.job_row("PTS-0001"),
        xlsx_files.job_row("PTS-0002", export_id="EXP-20261106-0001"),
        xlsx_files.job_row("PTS-0003"),
    ]
    assert problems(read_supplier_file("x.xlsx", xlsx_files.workbook(rows))) == [
        (F3, DIFFERING_EXPORT_IDS, {"export_ids": (EXPORT_ID, "EXP-20261106-0001")})
    ]


def test_f3_export_id_missing_in_one_row(xlsx_files):
    rows = [xlsx_files.job_row("PTS-0001"), xlsx_files.job_row("PTS-0002", export_id="  ")]
    assert problems(read_supplier_file("x.xlsx", xlsx_files.workbook(rows))) == [
        (F3, MISSING_EXPORT_ID, {})
    ]


def test_f3_missing_then_differing(xlsx_files):
    rows = [
        xlsx_files.job_row("PTS-0001"),
        xlsx_files.job_row("PTS-0002", export_id=None),
        xlsx_files.job_row("PTS-0003", export_id="EXP-20261106-0001"),
    ]
    assert [
        problem[1] for problem in problems(read_supplier_file("x.xlsx", xlsx_files.workbook(rows)))
    ] == [
        MISSING_EXPORT_ID,
        DIFFERING_EXPORT_IDS,
    ]


def test_f3_export_id_is_compared_after_stripping(xlsx_files):
    rows = [
        xlsx_files.job_row("PTS-0001"),
        xlsx_files.job_row("PTS-0002", export_id=f" {EXPORT_ID} "),
    ]
    result = read_supplier_file("x.xlsx", xlsx_files.workbook(rows))
    assert isinstance(result, SupplierFileContent)
    assert result.export_id == EXPORT_ID


# Raw cells (AD-10, AD-13) ---------------------------------------------------------------


def test_ad10_formula_is_read_as_its_text_and_never_evaluated(xlsx_files):
    row = xlsx_files.job_row(weight="=1+1", comment='=HYPERLINK("http://example.com")')
    result = read_supplier_file("x.xlsx", xlsx_files.workbook([row]))
    cells = result.rows[0].cells
    assert cells["weight"] == RawCell(CellKind.FORMULA, "=1+1")
    assert cells["comment"] == RawCell(CellKind.FORMULA, '=HYPERLINK("http://example.com")')


def test_ad13_raw_cells_are_lossless(xlsx_files):
    row = xlsx_files.job_row(
        weight=0.1,
        room=7,
        revision=True,
        comment="  tekst  ",
        material=datetime(2026, 11, 21, 8, 30),
    )
    cells = read_supplier_file("x.xlsx", xlsx_files.workbook([row])).rows[0].cells
    assert cells["weight"] == RawCell(CellKind.NUMBER, Decimal("0.1"))
    assert cells["room"] == RawCell(CellKind.NUMBER, Decimal(7))
    assert cells["revision"] == RawCell(CellKind.BOOL, True)
    assert cells["comment"] == RawCell(CellKind.TEXT, "  tekst  ")
    assert cells["material"] == RawCell(CellKind.DATE, datetime(2026, 11, 21, 8, 30))


def test_ad13_error_cell(xlsx_files):
    def add_error(sheet):
        sheet["P2"].value = "#DIV/0!"
        sheet["P2"].data_type = "e"

    data = xlsx_files.edit(xlsx_files.example("valid.xlsx"), add_error)
    cells = read_supplier_file("x.xlsx", data).rows[0].cells
    assert cells["weight"] == RawCell(CellKind.ERROR, "#DIV/0!")


def test_is_blank():
    assert is_blank(EMPTY_CELL)
    assert is_blank(RawCell(CellKind.TEXT, " \t\n"))
    assert not is_blank(RawCell(CellKind.TEXT, "x"))
    assert not is_blank(RawCell(CellKind.NUMBER, Decimal(0)))
    assert not is_blank(RawCell(CellKind.FORMULA, "="))


def test_problem_is_plain_data():
    assert FileProblem(F1, MACRO) == FileProblem(F1, MACRO, {})


def test_nfr5_reading_500_rows_takes_under_5_seconds():
    """A 500-row file from the production writer, with the full template around it."""
    rows = [
        export_row(
            {
                "job_id": f"PTS-{n:04d}",
                "room": f"{n % 50:04d}",
                "drawing_number": f"DEMO-{n:04d}",
                "revision": "A",
                "supplier": "Leverandør Alfa",
                "due_date": date(2026, 12, 4),
                "material": date(2026, 11, 2),
                "weight": Decimal("12.5"),
                "comment": "Kommentar",
            },
            EXPORT_ID,
            date(2026, 11, 20),
        )
        for n in range(1, MAX_JOB_ROWS + 1)
    ]
    data = supplier_file(rows)
    start = time.perf_counter()
    result = read_supplier_file("x.xlsx", data)
    assert time.perf_counter() - start < 5
    assert isinstance(result, SupplierFileContent)
    assert len(result.rows) == MAX_JOB_ROWS


def test_ad6_first_of_two_equal_headers_is_used(xlsx_files):
    headers = [*xlsx_files.headers, "Rom"]
    row = [*xlsx_files.job_row(room="0101"), "9999"]
    result = read_supplier_file("x.xlsx", xlsx_files.workbook([row], headers))
    assert isinstance(result, SupplierFileContent)
    assert result.rows[0].cells["room"] == RawCell(CellKind.TEXT, "0101")


def test_ad13_non_finite_number_is_an_error_cell(xlsx_files):
    data = xlsx_files.workbook([xlsx_files.job_row(weight=123456)])
    with ZipFile(BytesIO(data)) as archive:
        sheet = archive.read("xl/worksheets/sheet1.xml")
    assert sheet.count(b"<v>123456</v>") == 1
    data = xlsx_files.with_members(
        data, {"xl/worksheets/sheet1.xml": sheet.replace(b"<v>123456</v>", b"<v>1E999</v>")}
    )
    cells = read_supplier_file("x.xlsx", data).rows[0].cells
    assert cells["weight"] == RawCell(CellKind.ERROR, "inf")


def test_unreadable_file_is_logged_without_its_content(caplog):
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("readme.txt", "hemmelig innhold")
    with caplog.at_level("WARNING", logger="pts"):
        assert problems(read_supplier_file("x.xlsx", stream.getvalue())) == [(F1, UNREADABLE, {})]
    assert [record.name for record in caplog.records] == ["pts"]
    assert caplog.records[0].exc_info is not None
    assert "hemmelig" not in caplog.text

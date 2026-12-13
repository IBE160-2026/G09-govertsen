"""FR-7, FR-9, NFR-10, AD-10: the fixed Norwegian template of the supplier file.

Each test opens the generated workbook with openpyxl, as Excel would read the file.
"""

import zipfile
from datetime import date
from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import Workbook, load_workbook

from pts.domain.exports import export_row
from pts.domain.fields import (
    CONTROL_CHARACTER,
    FIELDS_BY_KEY,
    FILE_FIELDS,
    FieldType,
    FileColumn,
    normalize_text,
    text_error,
)
from pts.excel.supplier_file import cell_value, supplier_file
from pts.excel.writer import workbook_bytes, write_table

EXPORT_ID = "EXP-20261213-0001"
EXPORT_DATE = date(2026, 12, 13)
LOCKED_COLUMNS = "ABCDEFGHI"
EDITABLE_COLUMNS = "JKLMNOPQRST"
GREY, YELLOW, RED, ORANGE = "E7E6E6", "FFF2CC", "FFC7CE", "FFD966"
NEW_REVISION = "F8CBAD"  # light red, as in the template draft


def job(new_revision=False, **values) -> dict:
    base = {
        "job_id": "PTS-0001",
        "room": "0101",
        "drawing_number": "DEMO-0101-A001",
        "revision": "B",
        "supplier": "Leverandør Alfa",
        "due_date": date(2026, 12, 4),
        "material": date(2026, 11, 16),
        "welded": date(2026, 11, 18),
        "weight": Decimal("125.5"),
        "stopped": False,
    }
    return export_row({**base, **values}, EXPORT_ID, EXPORT_DATE, new_revision=new_revision)


ROWS = [
    job(),
    job(job_id="PTS-0002", stopped=True, stop_reason="other", comment="=SUM(A1)"),
]


@pytest.fixture(scope="module")
def workbook():
    return load_workbook(BytesIO(supplier_file(ROWS)))


@pytest.fixture(scope="module")
def sheet(workbook):
    return workbook["Jobber"]


def column_of(label: str) -> str:
    return next(chr(ord("A") + i) for i, spec in enumerate(FILE_FIELDS) if spec.label == label)


def fill(cell) -> str:
    return cell.fill.fgColor.rgb[-6:]


def test_fr7_sheets_in_order_instructions_shown_lists_hidden(workbook):
    assert workbook.sheetnames == ["Instruksjoner", "Jobber", "Lister"]
    assert workbook.active.title == "Instruksjoner"
    assert workbook["Lister"].sheet_state == "veryHidden"
    assert workbook["Jobber"].sheet_state == "visible"
    assert not workbook["Jobber"].sheet_view.tabSelected


@pytest.mark.parametrize("name", ["Instruksjoner", "Jobber", "Lister"])
def test_fr7_every_sheet_is_protected_without_a_password(workbook, name):
    protection = workbook[name].protection
    assert protection.sheet
    assert not protection.password


def test_fr7_columns_follow_the_registry(sheet):
    assert [cell.value for cell in sheet[1]] == [spec.label for spec in FILE_FIELDS]
    locked = "".join(
        chr(ord("A") + i)
        for i, spec in enumerate(FILE_FIELDS)
        if spec.file_column is FileColumn.LOCKED
    )
    assert locked == LOCKED_COLUMNS
    assert len(FILE_FIELDS) == len(LOCKED_COLUMNS + EDITABLE_COLUMNS)


def test_fr7_colours_locks_and_frozen_panes(sheet):
    for cell in sheet[1]:
        assert cell.font.bold and cell.protection.locked
    assert {fill(sheet[f"{c}1"]) for c in LOCKED_COLUMNS} == {"595959"}
    assert {fill(sheet[f"{c}1"]) for c in EDITABLE_COLUMNS} == {"1F4E78"}
    for row in (2, 3):
        for column in LOCKED_COLUMNS:
            cell = sheet[f"{column}{row}"]
            assert (fill(cell), cell.protection.locked) == (GREY, True), cell.coordinate
        for column in EDITABLE_COLUMNS:
            cell = sheet[f"{column}{row}"]
            assert (fill(cell), cell.protection.locked) == (YELLOW, False), cell.coordinate
    assert sheet.freeze_panes == "F2"


def test_fr7_workbook_structure_is_locked_without_a_password(workbook):
    assert workbook.security.lockStructure
    assert not workbook.security.workbookPassword


def test_fr7_supplier_cannot_add_rows_or_type_outside_the_data(sheet):
    protection = sheet.protection
    assert protection.insertRows and protection.deleteRows
    assert protection.insertColumns and protection.deleteColumns
    # Formatting cells is refused; resizing rows and columns is allowed by design.
    assert protection.formatCells
    assert not protection.formatColumns and not protection.formatRows
    # Only the data rows are unlocked: the row below them stays locked.
    assert sheet.max_row == 3
    assert all(sheet[f"{column}4"].protection.locked for column in EDITABLE_COLUMNS)


def validations(sheet) -> dict[str, object]:
    """Each validated data range, by its first column letter."""
    found = {}
    for validation in sheet.data_validations.dataValidation:
        for cell_range in validation.sqref.ranges:
            found[cell_range.coord.split(":")[0].rstrip("0123456789")] = (
                validation,
                cell_range.coord,
            )
    return found


def test_fr9_dropdowns_are_fed_from_lister_with_exactly_the_allowed_values(workbook, sheet):
    lists = workbook["Lister"]
    found = validations(sheet)
    for label, expected in [
        ("Stoppet", ["Ja", "Nei"]),
        ("Årsak til stopp", ["Tegningsfeil", "Mangler materiale", "Ønsker kontroll", "Annet"]),
    ]:
        column = column_of(label)
        validation, coord = found[column]
        assert validation.type == "list"
        assert coord == f"{column}2:{column}3"
        assert validation.errorStyle == "stop" and validation.showErrorMessage
        sheet_name, cells = validation.formula1.split("!")
        assert sheet_name == "'Lister'"
        values = [cell.value for row in lists[cells.replace("$", "")] for cell in row]
        assert values == expected


def test_fr9_stage_and_expected_dates_accept_only_dates_in_range(sheet):
    found = validations(sheet)
    date_columns = [
        column_of(spec.label)
        for spec in FILE_FIELDS
        if spec.type is FieldType.DATE and spec.file_column is FileColumn.EDITABLE
    ]
    assert date_columns == list("JKLMNOS")
    for column in date_columns:
        validation, coord = found[column]
        assert coord == f"{column}2:{column}3"
        assert (validation.type, validation.operator) == ("date", "between")
        assert (validation.formula1, validation.formula2) == ("DATE(2000,1,1)", "DATE(2099,12,31)")
        assert validation.errorStyle == "stop" and validation.showErrorMessage
        assert validation.errorTitle == "Ugyldig dato"
        assert "01.01.2000" in validation.error
    assert column_of("Frist") not in found


def test_fr9_comment_length_is_checked_in_the_file(sheet):
    validation, coord = validations(sheet)[column_of("Kommentar / avviksbeskrivelse")]
    assert coord == "T2:T3"
    assert (validation.type, validation.operator, validation.formula1) == (
        "textLength",
        "lessThanOrEqual",
        "1000",
    )
    assert validation.errorStyle == "stop" and validation.showErrorMessage
    assert validation.error == "Kommentaren kan ha høyst 1000 tegn."


def test_multi_line_comment_round_trips_through_the_file():
    raw = "Linje 1\r\nLinje 2\tmed tab\rLinje 3"
    comment = normalize_text(raw)
    assert comment == "Linje 1\nLinje 2\tmed tab\nLinje 3"
    assert text_error(FIELDS_BY_KEY["comment"], comment) is None
    content = supplier_file([job(comment=comment)])
    cell = load_workbook(BytesIO(content))["Jobber"][
        f"{column_of('Kommentar / avviksbeskrivelse')}2"
    ]
    assert cell.value == comment


@pytest.mark.parametrize("char", ["\ufffe", "\uffff", "\x0b", "\x00"])
def test_characters_the_file_cannot_hold_are_refused(char):
    assert text_error(FIELDS_BY_KEY["comment"], f"A{char}B") == CONTROL_CHARACTER


def test_fr9_weight_accepts_only_numbers_greater_than_zero(sheet):
    validation, coord = validations(sheet)[column_of("Vekt (kg)")]
    assert coord == "P2:P3"
    assert (validation.type, validation.operator, validation.formula1) == (
        "decimal",
        "greaterThan",
        "0",
    )
    assert validation.errorStyle == "stop"
    assert validation.error == "Skriv vekten i kg som et tall større enn 0."


def rules(sheet) -> dict[str, list]:
    return {
        str(cf.sqref): [(rule.formula, rule.dxf.fill.bgColor.rgb[-6:]) for rule in cf.rules]
        for cf in sheet.conditional_formatting
    }


def test_fr9_missing_values_and_stage_order_are_highlighted(sheet):
    found = rules(sheet)
    assert found["R2:R3"] == [(['AND($Q2="Ja",$R2="")'], RED)]
    assert found["T2:T3"] == [(['AND($R2="Annet",$T2="")'], RED)]
    assert found["K2:K3"] == [(['AND($K2<>"",COUNTBLANK($J2:$J2)>0)'], ORANGE)]
    assert found["O2:O3"] == [(['AND($O2<>"",COUNTBLANK($J2:$N2)>0)'], ORANGE)]
    assert set(found) == {"R2:R3", "T2:T3", "K2:K3", "L2:L3", "M2:M3", "N2:N3", "O2:O3"}


def test_fr9_header_comments_explain_stage_order_stoppet_and_revision_note(sheet):
    assert "rekkefølge" in sheet[f"{column_of('Sveiset')}1"].comment.text
    assert "Ja krever årsak" in sheet[f"{column_of('Stoppet')}1"].comment.text
    assert "NY REVISJON" in sheet[f"{column_of('Revisjonsmerknad')}1"].comment.text


def test_fr7_instructions_in_norwegian(workbook):
    text = "\n".join(
        str(cell.value) for cell in workbook["Instruksjoner"]["A"] if cell.value is not None
    )
    assert "Slik fyller du ut fila" in text
    assert f"Eksport-ID: {EXPORT_ID}" in text and "13.12.2026" in text
    assert "Leverandør Alfa" in text
    assert "«Ja» eller «Nei»" in text
    assert "«Tegningsfeil», «Mangler materiale», «Ønsker kontroll» eller «Annet»" in text
    assert "Grå kolonner er låst. Ikke endre dem." in text
    assert "Ikke endre Eksport-ID." in text
    assert "Vi kontrollerer alle regler på nytt når fila leses inn." in text


def test_fr7_room_is_text_and_keeps_its_leading_zero(sheet):
    cell = sheet[f"{column_of('Rom')}2"]
    assert (cell.value, cell.data_type, cell.number_format) == ("0101", "s", "@")


def test_ad10_comment_starting_with_equals_is_text_not_a_formula():
    content = supplier_file(ROWS)
    cell = load_workbook(BytesIO(content))["Jobber"][
        f"{column_of('Kommentar / avviksbeskrivelse')}3"
    ]
    assert (cell.value, cell.data_type) == ("=SUM(A1)", "s")
    archive = zipfile.ZipFile(BytesIO(content))
    for name in archive.namelist():
        if name.startswith("xl/worksheets/"):
            assert b"<f>" not in archive.read(name), name


def test_styling_leaves_the_stored_values_unchanged():
    sheet = load_workbook(BytesIO(supplier_file(ROWS)))["Jobber"]
    plain = Workbook()
    write_table(
        plain.active,
        [spec.label for spec in FILE_FIELDS],
        ([cell_value(spec, row[spec.key]) for spec in FILE_FIELDS] for row in ROWS),
    )
    expected = load_workbook(BytesIO(workbook_bytes(plain))).active
    as_read = [[(cell.value, cell.data_type) for cell in row] for row in sheet.iter_rows()]
    assert as_read == [[(cell.value, cell.data_type) for cell in row] for row in expected]


def test_fr10_new_revision_cells_are_light_red_bold_dark_red_and_locked():
    rows = [job(), job(new_revision=True, job_id="PTS-0002")]
    sheet = load_workbook(BytesIO(supplier_file(rows)))["Jobber"]
    revision, note = column_of("Revisjon"), column_of("Revisjonsmerknad")
    assert (sheet[f"{note}2"].value, sheet[f"{note}3"].value) == (None, "NY REVISJON")
    for column in (revision, note):
        marked, plain = sheet[f"{column}3"], sheet[f"{column}2"]
        assert (fill(marked), marked.font.bold, marked.font.color.rgb[-6:]) == (
            NEW_REVISION,
            True,
            "9C0006",
        )
        assert marked.protection.locked
        assert (fill(plain), bool(plain.font.bold), plain.protection.locked) == (GREY, False, True)
    # The rest of the marked row keeps the normal style.
    assert fill(sheet[f"{column_of('Jobb-ID')}3"]) == GREY
    assert not sheet[f"{column_of('Jobb-ID')}3"].font.bold


def test_fr10_only_the_new_revision_note_gets_the_red_style():
    other = job(job_id="PTS-0002")
    other["revision_note"] = "noe annet"
    sheet = load_workbook(BytesIO(supplier_file([other])))["Jobber"]
    for label in ("Revisjon", "Revisjonsmerknad"):
        cell = sheet[f"{column_of(label)}2"]
        assert (fill(cell), bool(cell.font.bold)) == (GREY, False), label

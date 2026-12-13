"""FR-8, FR-15a, AD-13, AD-14: file cells normalized, E/D/F compared, one write list per row."""

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from decimal import Decimal

import pytest

from pts.domain.cells import EMPTY_CELL, CellKind, RawCell
from pts.domain.comparison import (
    EDITABLE_FIELDS,
    Case,
    Match,
    Write,
    compare_field,
    evaluate_import,
    normalize_file_cell,
)
from pts.domain.fields import FIELDS_BY_KEY, INVALID, FileColumn

SUPPLIER = "Leverandør Test"
DATE, WEIGHT, STOPPED, REASON, COMMENT = (
    FIELDS_BY_KEY[key] for key in ("welded", "weight", "stopped", "stop_reason", "comment")
)


def text(value):
    return RawCell(CellKind.TEXT, value)


def number(value):
    return RawCell(CellKind.NUMBER, Decimal(value))


def cell(kind, value):
    return RawCell(kind, value)


# --- The five cases (FR-15a) -------------------------------------------------------------


@pytest.mark.parametrize(
    ("export", "current", "file", "expected"),
    [
        ("a", "a", "a", Case.NO_CHANGE),  # CASE_1
        (None, None, None, Case.NO_CHANGE),
        ("a", "a", "b", Case.APPLIED),  # CASE_2
        (None, None, "b", Case.APPLIED),
        ("a", "a", None, Case.APPLIED),  # a value cleared in the file is a change too
        ("a", "b", "a", Case.PTS_KEPT),  # CASE_3
        ("a", "b", "c", Case.CONFLICT),  # CASE_4
        (None, "b", "c", Case.CONFLICT),
        ("a", "b", "b", Case.ALREADY_EQUAL),  # CASE_5
        ("a", None, None, Case.ALREADY_EQUAL),
        ("a", "a", INVALID, None),
        ("a", "b", INVALID, None),
    ],
)
def test_fr15a_case_of_e_d_f(export, current, file, expected):
    assert compare_field(export, current, file) is expected


def test_fr15a_values_are_compared_canonically():
    assert compare_field(Decimal("64.5"), Decimal("64.5"), Decimal("64.50")) is Case.NO_CHANGE
    assert compare_field(False, False, False) is Case.NO_CHANGE
    assert compare_field(date(2026, 11, 23), date(2026, 11, 23), date(2026, 11, 23)) is (
        Case.NO_CHANGE
    )


# --- File cell normalization (AD-13, Design Notes) -----------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (cell(CellKind.DATE, date(2026, 11, 23)), date(2026, 11, 23)),
        (cell(CellKind.DATE, datetime(2026, 11, 23)), date(2026, 11, 23)),
        (text("23.11.2026"), date(2026, 11, 23)),
        (text(" 2026-11-23 "), date(2026, 11, 23)),
        (text("1.2.2026"), date(2026, 2, 1)),
        (EMPTY_CELL, None),
        (text("   "), None),
        (text(" \u200b "), None),  # only invisible characters is empty, not INVALID
        (cell(CellKind.DATE, datetime(2026, 11, 23, 8, 30)), INVALID),
        (cell(CellKind.DATE, datetime(2026, 11, 23, 0, 0, 0, 1)), INVALID),
        (cell(CellKind.DATE, time(8, 30)), INVALID),
        (cell(CellKind.DATE, timedelta(days=1)), INVALID),
        (cell(CellKind.DATE, date(1999, 12, 31)), INVALID),
        (cell(CellKind.DATE, date(2100, 1, 1)), INVALID),
        (text("31.12.1999"), INVALID),
        (text("01.01.2100"), INVALID),
        (text("31.02.2026"), INVALID),
        (text("23/11/2026"), INVALID),
        (number("46349"), INVALID),
        (cell(CellKind.FORMULA, "=TODAY()"), INVALID),
        (cell(CellKind.BOOL, True), INVALID),
        (cell(CellKind.ERROR, "#VALUE!"), INVALID),
    ],
    ids=repr,
)
def test_ad13_date_cell(raw, expected):
    assert normalize_file_cell(DATE, raw) == expected


def test_ad13_date_range_ends_are_valid():
    assert normalize_file_cell(DATE, text("01.01.2000")) == date(2000, 1, 1)
    assert normalize_file_cell(DATE, text("2099-12-31")) == date(2099, 12, 31)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (number("64.50"), Decimal("64.5")),
        (number("0"), Decimal("0")),  # rejecting 0 and negatives is Story 3.5 (R8)
        (number("-3"), Decimal("-3")),
        (EMPTY_CELL, None),
        (text(" "), None),
        (text("\u200b"), None),
        (text("64.5"), INVALID),
        (text("64,5"), INVALID),
        (cell(CellKind.FORMULA, "=60+4.5"), INVALID),
        (cell(CellKind.BOOL, True), INVALID),
        (cell(CellKind.ERROR, "#DIV/0!"), INVALID),
        (cell(CellKind.DATE, date(2026, 11, 23)), INVALID),
        (cell(CellKind.NUMBER, Decimal("NaN")), INVALID),
    ],
    ids=repr,
)
def test_ad13_weight_cell(raw, expected):
    assert normalize_file_cell(WEIGHT, raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("65.0", "65"),
        ("65", "65"),
        ("64.50", "64.5"),
        ("100", "100"),
        ("1E+2", "100"),
        ("0.00", "0"),
        ("125.250", "125.25"),
        ("-3.10", "-3.1"),
    ],
)
def test_ad13_weight_is_one_canonical_decimal(raw, expected):
    assert str(normalize_file_cell(WEIGHT, number(raw))) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (text("Ja"), True),
        (text(" ja "), True),
        (text("JA"), True),
        (text("Nei"), False),
        (text("nei "), False),
        (EMPTY_CELL, False),
        (text("  "), False),
        (text("\u200b"), False),
        (text("Yes"), INVALID),
        (text("J"), INVALID),
        (cell(CellKind.BOOL, True), INVALID),
        (cell(CellKind.BOOL, False), INVALID),
        (number("1"), INVALID),
        (cell(CellKind.FORMULA, '="Ja"'), INVALID),
        (cell(CellKind.ERROR, "#N/A"), INVALID),
    ],
    ids=repr,
)
def test_ad13_stopped_cell(raw, expected):
    assert normalize_file_cell(STOPPED, raw) is expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (text("Tegningsfeil"), "drawing_issue"),
        (text(" mangler MATERIALE "), "missing_material"),
        (text("ønsker kontroll"), "check_requested"),
        (text("Annet"), "other"),
        (EMPTY_CELL, None),
        (text(" "), None),
        (text("\u200b\ufeff"), None),
        (text("drawing_issue"), INVALID),
        (text("Ukjent"), INVALID),
        (number("1"), INVALID),
        (cell(CellKind.FORMULA, '="Annet"'), INVALID),
        (cell(CellKind.BOOL, True), INVALID),
    ],
    ids=repr,
)
def test_ad13_stop_reason_cell(raw, expected):
    assert normalize_file_cell(REASON, raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (text("  Klar for sluttkontroll.  "), "Klar for sluttkontroll."),
        (text("linje 1\r\nlinje 2"), "linje 1\nlinje 2"),
        (text("   "), None),
        (text("\u200b \u2060"), None),  # only invisible characters is empty
        (EMPTY_CELL, None),
        (
            cell(CellKind.FORMULA, '=HYPERLINK("http://example.com")'),
            '=HYPERLINK("http://example.com")',
        ),
        (number("64.50"), "64.50"),
        (number("1E+2"), "100"),
        (text("x" * 1000), "x" * 1000),
        (text("x" * 1001), INVALID),
        (text("styre\x07tegn"), INVALID),
        (cell(CellKind.BOOL, True), INVALID),
        (cell(CellKind.DATE, date(2026, 11, 23)), INVALID),
        (cell(CellKind.ERROR, "#REF!"), INVALID),
    ],
    ids=repr,
)
def test_ad13_comment_cell(raw, expected):
    assert normalize_file_cell(COMMENT, raw) == expected


def test_ad6_editable_fields_come_from_the_registry():
    assert [spec.key for spec in EDITABLE_FIELDS] == [
        "material",
        "welded",
        "inspected",
        "blasted",
        "painted",
        "final_inspection",
        "weight",
        "stopped",
        "stop_reason",
        "expected_delivery_date",
        "comment",
    ]
    assert all(spec.file_column is FileColumn.EDITABLE for spec in EDITABLE_FIELDS)


# --- evaluate_import (AD-14) ----------------------------------------------------------------


@dataclass(frozen=True)
class Row:
    row_number: int
    cells: dict = field(default_factory=dict)


def values(**changes):
    """A job's canonical values as `export_row` gives them: every editable field empty."""
    base = {spec.key: None for spec in EDITABLE_FIELDS}
    return {**base, "job_id": "PTS-0001", "supplier": SUPPLIER, "stopped": False, **changes}


def file_row(row_number=2, job_id="PTS-0001", **cells):
    """A file row as exported from `values()`, with `cells` replaced."""
    return Row(row_number, {"job_id": text(job_id), **cells})


def evaluate(row, export=None, current=None):
    export = values() if export is None else export
    current = export if current is None else current
    return evaluate_import([row], {"PTS-0001": export}, {"PTS-0001": current}, SUPPLIER).rows[0]


def test_case_1_unchanged_row_writes_nothing():
    result = evaluate(file_row())
    assert result.matched and result.match is Match.MATCHED
    assert result.row_number == 2 and result.job_id == "PTS-0001"
    assert {key: comparison.case for key, comparison in result.fields.items()} == {
        spec.key: Case.NO_CHANGE for spec in EDITABLE_FIELDS
    }
    assert result.writes == ()


def test_case_2_supplier_change_writes_d_to_f():
    exported = values(material=date(2026, 11, 2))
    row = file_row(welded=text("24.11.2026"), material=text(""))
    result = evaluate(row, exported)
    assert result.fields["welded"].case is Case.APPLIED
    assert result.fields["material"].case is Case.APPLIED
    assert result.writes == (
        Write("material", date(2026, 11, 2), None),
        Write("welded", None, date(2026, 11, 24)),
    )


def test_case_2_stopped_ja_and_stop_reason_are_written():
    row = file_row(stopped=text(" ja "), stop_reason=text("tegningsfeil"))
    result = evaluate(row)
    assert result.fields["stopped"].case is Case.APPLIED
    assert result.fields["stop_reason"].case is Case.APPLIED
    assert result.writes == (
        Write("stopped", False, True),
        Write("stop_reason", None, "drawing_issue"),
    )


def test_case_2_weight_is_written_as_its_canonical_decimal():
    result = evaluate(file_row(weight=number("65.0")), values(weight=Decimal("64.5")))
    assert result.writes == (Write("weight", Decimal("64.5"), Decimal("65")),)
    assert str(result.writes[0].new) == "65"


def test_invisible_only_comment_equals_an_empty_export():
    result = evaluate(file_row(comment=text("\u200b")))
    assert result.fields["comment"].case is Case.NO_CHANGE
    assert result.writes == ()


def test_case_3_pts_value_is_kept():
    result = evaluate(file_row(), values(), values(welded=date(2026, 11, 25)))
    comparison = result.fields["welded"]
    assert comparison.case is Case.PTS_KEPT
    assert (comparison.export, comparison.current, comparison.file) == (
        None,
        date(2026, 11, 25),
        None,
    )
    assert result.writes == ()


def test_case_4_conflict_writes_nothing():
    row = file_row(welded=text("24.11.2026"))
    result = evaluate(row, values(), values(welded=date(2026, 11, 25)))
    assert result.fields["welded"].case is Case.CONFLICT
    assert result.writes == ()


def test_case_5_file_equal_to_pts_writes_nothing():
    row = file_row(welded=text("25.11.2026"))
    result = evaluate(row, values(), values(welded=date(2026, 11, 25)))
    assert result.fields["welded"].case is Case.ALREADY_EQUAL
    assert result.writes == ()


@pytest.mark.parametrize(
    "raw",
    [
        cell(CellKind.DATE, datetime(2026, 11, 23)),
        cell(CellKind.DATE, date(2026, 11, 23)),
        text("23.11.2026"),
        text("2026-11-23"),
    ],
    ids=repr,
)
def test_date_forms_equal_the_export(raw):
    result = evaluate(file_row(inspected=raw), values(inspected=date(2026, 11, 23)))
    assert result.fields["inspected"].case is Case.NO_CHANGE
    assert result.writes == ()


def test_weight_equal_as_numbers():
    result = evaluate(file_row(weight=number("64.50")), values(weight=Decimal("64.5")))
    assert result.fields["weight"].case is Case.NO_CHANGE
    assert result.writes == ()


def test_stopped_empty_equals_nei():
    result = evaluate(file_row(stopped=EMPTY_CELL), values(stopped=False))
    assert result.fields["stopped"].case is Case.NO_CHANGE
    assert result.writes == ()


@pytest.mark.parametrize(
    ("key", "raw"),
    [
        ("weight", text("64.5")),
        ("welded", cell(CellKind.FORMULA, "=DATE(2026,11,23)")),
        ("stopped", text("Kanskje")),
        ("stop_reason", text("Ferie")),
    ],
    ids=repr,
)
def test_invalid_field_is_marked_and_never_written(key, raw):
    result = evaluate(file_row(**{key: raw}))
    comparison = result.fields[key]
    assert comparison.invalid and comparison.file is INVALID
    assert comparison.case is None
    assert result.writes == ()


def test_invalid_is_not_empty():
    # An exported weight with an invalid file value is neither kept as empty nor cleared.
    result = evaluate(file_row(weight=text("tekst")), values(weight=Decimal("10")))
    assert result.fields["weight"].case is None
    assert result.writes == ()


def test_a_rejected_row_writes_nothing_but_keeps_its_comparisons():
    row = file_row(weight=text("64.5"), welded=text("24.11.2026"))
    result = evaluate(row)
    assert result.rejected and result.writes == ()
    assert result.fields["welded"].case is Case.APPLIED


@pytest.mark.parametrize(
    ("job_id", "jobs", "exported", "expected"),
    [
        ("PTS-0099", {}, {}, Match.UNKNOWN_JOB),
        ("PTS-0001", {"PTS-0001": values(supplier="Leverandør Annen")}, {}, Match.OTHER_SUPPLIER),
        ("PTS-0001", {"PTS-0001": values()}, {}, Match.NOT_IN_EXPORT),
    ],
)
def test_no_job_row_is_marked_and_not_compared(job_id, jobs, exported, expected):
    row = file_row(job_id=job_id, welded=text("24.11.2026"))
    result = evaluate_import([row], exported, jobs, SUPPLIER).rows[0]
    assert result.match is expected and not result.matched
    assert result.job_id == job_id
    assert result.fields == {} and result.writes == ()


@pytest.mark.parametrize(
    "raw", [EMPTY_CELL, text("  "), number("1"), cell(CellKind.FORMULA, '="PTS-0001"')], ids=repr
)
def test_row_without_a_text_job_id_is_unknown(raw):
    row = Row(2, {"job_id": raw})
    result = evaluate_import([row], {"PTS-0001": values()}, {"PTS-0001": values()}, SUPPLIER)
    assert result.rows[0].match is Match.UNKNOWN_JOB
    assert result.rows[0].job_id is None


def test_job_id_is_trimmed():
    result = evaluate(file_row(job_id=" PTS-0001 "))
    assert result.matched and result.job_id == "PTS-0001"


def test_rows_keep_their_order_and_excel_row_numbers():
    rows = [file_row(5, "PTS-0002"), file_row(3, "PTS-0001")]
    jobs = {"PTS-0001": values(), "PTS-0002": values(job_id="PTS-0002")}
    result = evaluate_import(rows, jobs, jobs, SUPPLIER)
    assert [(row.row_number, row.job_id) for row in result.rows] == [
        (5, "PTS-0002"),
        (3, "PTS-0001"),
    ]

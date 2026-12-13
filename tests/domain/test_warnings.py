"""FR-14a and FR-30: W8, W10, W11 and the stop reason, through `evaluate_import`."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

import pytest

from pts.domain.cells import EMPTY_CELL, CellKind, RawCell
from pts.domain.comparison import EDITABLE_FIELDS, Write, evaluate_import

SUPPLIER = "Leverandør Test"
DUE = date(2026, 12, 4)


@dataclass(frozen=True)
class Row:
    row_number: int
    cells: dict


def text(value):
    return RawCell(CellKind.TEXT, value)


def day(value):
    return RawCell(CellKind.DATE, value)


def job(**changes):
    empty = {spec.key: None for spec in EDITABLE_FIELDS}
    locked = {
        "job_id": "PTS-0001",
        "export_date": date(2026, 11, 20),
        "room": "0101",
        "drawing_number": "DEMO-1001",
        "revision": "B",
        "revision_note": None,
        "supplier": SUPPLIER,
        "due_date": DUE,
    }
    return {**empty, **locked, "stopped": False, **changes}


def file_row(**cells):
    """A row holding every locked column as exported from `job()`, with `cells` replaced."""
    as_exported = {
        "job_id": text("PTS-0001"),
        "export_date": day(datetime(2026, 11, 20)),
        "room": text("0101"),
        "drawing_number": text("DEMO-1001"),
        "revision": text("B"),
        "revision_note": EMPTY_CELL,
        "supplier": text(SUPPLIER),
        "due_date": day(datetime(2026, 12, 4)),
    }
    return Row(2, {**as_exported, **cells})


def evaluate(row, exported=None, current=None):
    exported = job() if exported is None else exported
    current = exported if current is None else current
    return evaluate_import([row], {"PTS-0001": exported}, {"PTS-0001": current}, SUPPLIER).rows[0]


def warned(result):
    return [(found.rule, found.values.get("field")) for found in result.warnings]


def test_an_unchanged_row_has_no_warning():
    assert evaluate(file_row()).warnings == ()


@pytest.mark.parametrize("value", [text("A"), text("b"), EMPTY_CELL], ids=repr)
def test_w8_and_w10_a_revision_the_supplier_changed(value):
    result = evaluate(file_row(revision=value))
    assert warned(result) == [("W8", None), ("W10", "revision")]
    assert result.warnings[0].values == {"value": value, "current": "B"}
    assert not result.rejected and result.writes == ()


def test_w8_alone_when_the_revision_changed_in_pts():
    result = evaluate(file_row(), current=job(revision="C"))
    assert warned(result) == [("W8", None)]


def test_w10_alone_when_the_file_has_the_current_revision():
    result = evaluate(file_row(revision=text(" C ")), current=job(revision="C"))
    assert warned(result) == [("W10", "revision")]


@pytest.mark.parametrize(
    ("key", "raw"),
    [
        ("room", text("0102")),
        ("room", EMPTY_CELL),
        ("drawing_number", text("DEMO-9999")),
        ("supplier", text("Leverandør Annen")),
        ("revision_note", text("NY REVISJON")),
        ("export_date", day(datetime(2026, 11, 21))),
        ("due_date", day(datetime(2026, 12, 18))),
        ("due_date", day(datetime(2026, 12, 4, 8, 0))),
        ("due_date", RawCell(CellKind.FORMULA, "=TODAY()")),
    ],
    ids=repr,
)
def test_w10_a_changed_locked_cell_is_warned_and_never_written(key, raw):
    result = evaluate(file_row(**{key: raw}))
    assert warned(result) == [("W10", key)]
    assert result.warnings[0].values["value"] == raw
    assert result.writes == ()


@pytest.mark.parametrize(
    ("key", "raw"),
    [
        ("due_date", text("04.12.2026")),
        ("due_date", text("2026-12-04")),
        ("room", text("  0101 ")),
    ],
    ids=repr,
)
def test_w10_the_same_value_written_differently_is_no_change(key, raw):
    assert evaluate(file_row(**{key: raw})).warnings == ()


def test_w10_a_number_equal_to_the_exported_text_is_no_change():
    exported = job(room="101", revision="1")
    row = file_row(
        room=RawCell(CellKind.NUMBER, Decimal("101.0")),
        revision=RawCell(CellKind.NUMBER, Decimal("1")),
    )
    assert evaluate(row, exported).warnings == ()


@pytest.mark.parametrize(
    ("expected", "late"),
    [(DUE, False), (date(2026, 12, 5), True), (date(2026, 12, 3), False)],
)
def test_w11_only_after_the_due_date(expected, late):
    result = evaluate(file_row(expected_delivery_date=day(expected)))
    assert warned(result) == ([("W11", None)] if late else [])
    assert result.writes == (Write("expected_delivery_date", None, expected),)


def test_w11_uses_the_current_due_date_not_the_one_in_the_file():
    row = file_row(due_date=day(date(2026, 12, 31)), expected_delivery_date=day(date(2026, 12, 9)))
    result = evaluate(row)
    assert warned(result) == [("W10", "due_date"), ("W11", None)]
    assert result.warnings[1].values == {"expected": date(2026, 12, 9), "due": DUE}


def test_a_rejected_row_is_warned_too():
    result = evaluate(file_row(revision=text("A"), weight=text("tung")))
    assert result.rejected and warned(result) == [("W8", None), ("W10", "revision")]


def test_a_row_that_fails_r6_has_no_warning():
    row = file_row(job_id=text("PTS-0099"), revision=text("A"))
    result = evaluate(row)
    assert result.rejected and result.warnings == ()


# --- FR-30: the stop reason follows *Stoppet* ----------------------------------------------


@pytest.mark.parametrize("stopped", [text("Nei"), EMPTY_CELL], ids=repr)
def test_fr30_a_reason_without_stopped_is_ignored(stopped):
    result = evaluate(file_row(stopped=stopped, stop_reason=text("Tegningsfeil")))
    assert result.ignored_stop_reason and not result.rejected
    assert result.writes == () and result.warnings == ()


@pytest.mark.parametrize("reason", [text("Tegningsfeil"), EMPTY_CELL], ids=repr)
def test_fr30_stopped_nei_clears_the_reason_and_keeps_the_comment(reason):
    exported = job(stopped=True, stop_reason="drawing_issue", comment="Sprekk")
    row = file_row(stopped=text("Nei"), stop_reason=reason, comment=text("Sprekk"))
    result = evaluate(row, exported)
    assert result.writes == (
        Write("stopped", True, False),
        Write("stop_reason", "drawing_issue", None),
    )
    assert result.ignored_stop_reason is (reason is not EMPTY_CELL)


def test_fr30_clears_a_reason_changed_after_the_export():
    exported = job(stopped=True, stop_reason="drawing_issue")
    current = job(stopped=True, stop_reason="other")
    result = evaluate(file_row(stopped=text("Nei")), exported, current)
    assert result.writes == (Write("stopped", True, False), Write("stop_reason", "other", None))


def test_fr30_keeps_the_reason_when_stopped():
    row = file_row(stopped=text("Ja"), stop_reason=text("Tegningsfeil"))
    result = evaluate(row)
    assert not result.ignored_stop_reason
    assert [write.field for write in result.writes] == ["stopped", "stop_reason"]


def test_fr30_gives_no_note_on_a_rejected_row():
    result = evaluate(file_row(stop_reason=text("Tegningsfeil"), weight=text("tung")))
    assert result.rejected and not result.ignored_stop_reason


@pytest.mark.parametrize(
    ("current_due", "late"), [(date(2026, 12, 1), True), (date(2026, 12, 31), False)]
)
def test_w11_follows_a_due_date_changed_after_the_export(current_due, late):
    row = file_row(expected_delivery_date=day(date(2026, 12, 4)))
    result = evaluate(row, exported=job(), current=job(due_date=current_due))
    assert warned(result) == ([("W11", None)] if late else [])
    if late:
        assert result.warnings[0].values["due"] == current_due

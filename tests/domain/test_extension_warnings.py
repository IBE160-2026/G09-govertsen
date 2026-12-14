"""Story 7.2: the stage-order rule W12 (FR-14b)."""

from datetime import date

import pytest

from pts.domain.cells import CellKind, RawCell
from pts.domain.comparison import Case, Cause, evaluate_import
from pts.domain.warnings import stage_warnings
from pts.excel.reader import FileRow

TODAY = date(2026, 11, 27)


def day(number: int) -> date:
    return date(2026, 11, number)


@pytest.mark.parametrize(
    ("dates", "codes"),
    [
        ({}, []),
        ({"material": day(1), "welded": day(1), "inspected": day(2)}, []),
        ({"welded": day(1)}, ["stage_without_earlier"]),
        ({"material": day(5), "welded": day(4)}, ["stage_before_earlier"]),
        ({"material": day(28)}, ["stage_in_future"]),
        ({"material": day(27)}, []),
        ({"material": day(9), "welded": day(3), "inspected": day(5)}, ["stage_before_earlier"] * 2),
    ],
)
def test_w12_cases(dates, codes):
    assert [result.code for result in stage_warnings(dates, TODAY)] == codes


JOB = "PTS-0001"


def evaluate(export: dict, current: dict, file: dict, causes=None):
    """One row of one job through the whole evaluation; unnamed cells are empty."""
    cells = {"job_id": RawCell(CellKind.TEXT, JOB)}
    cells |= {key: RawCell(CellKind.DATE, value) for key, value in file.items() if value}
    base = {"supplier": "S", "revision": "A", "stopped": False}
    row = FileRow(2, cells)
    found = evaluate_import([row], {JOB: base | export}, {JOB: base | current}, "S", causes=causes)
    return found.rows[0]


def later(row) -> list[tuple[str, object]]:
    return [(w.rule, w.values["user"]) for w in row.warnings if w.rule in ("W14", "W15")]


@pytest.mark.parametrize(
    ("by_hand", "rule"), [(True, "W15"), (False, "W14")], ids=["by hand", "import"]
)
@pytest.mark.parametrize(
    ("file", "case", "conflict"),
    [(None, Case.PTS_KEPT, False), (day(21), Case.CONFLICT, True)],
    ids=["kept", "conflict"],
)
def test_fr27b_the_cause_of_the_latest_change_decides_w14_or_w15(
    by_hand, rule, file, case, conflict
):
    causes = {(JOB, "material"): Cause(by_hand, day(26), "Ingrid")}
    row = evaluate({}, {"material": day(20)}, {"material": file}, causes)
    assert row.fields["material"].case is case and row.has_conflicts is conflict
    assert later(row) == [(rule, "Ingrid")]


def test_fr27b_case_5_gives_no_warning():
    row = evaluate({}, {"material": day(20)}, {"material": day(20)})
    assert row.fields["material"].case is Case.ALREADY_EQUAL and later(row) == []


def test_w12_a_conflicting_empty_cell_removes_nothing():
    row = evaluate({"material": day(2)}, {"material": day(3)}, {"material": None})
    assert row.has_conflicts and [w.rule for w in row.warnings] == ["W15"]


def stop_row(export, current, file):
    cells = {"job_id": RawCell(CellKind.TEXT, JOB)}
    cells |= {key: RawCell(CellKind.TEXT, value) for key, value in file.items()}
    base = {"supplier": "S", "revision": "A", "stopped": False}
    row = FileRow(2, cells)
    return evaluate_import([row], {JOB: base | export}, {JOB: base | current}, "S").rows[0]


def test_fr30_no_choice_on_a_reason_that_is_cleared_anyway():
    stopped = {"stopped": True, "stop_reason": "drawing_issue"}
    row = stop_row(stopped, stopped | {"stop_reason": "missing_material"}, {"stopped": "Nei"})
    assert row.conflicts == ()
    assert [(w.field, w.new) for w in row.writes] == [("stopped", False), ("stop_reason", None)]


def test_fr15a_the_joint_decision_keeps_a_value_the_supplier_did_not_touch():
    export = {"stopped": True, "stop_reason": "drawing_issue", "comment": "a"}
    file = {"stopped": "Ja", "stop_reason": "Mangler materiale", "comment": "a"}
    current = export | {"stop_reason": "check_requested", "comment": "by hand"}
    row = stop_row(export, current, file)
    assert [value.field for value in row.conflicts[0].fields] == ["stop_reason"]


def test_fr30_the_joint_decision_takes_everything_when_keeping_would_break_a_rule():
    # Unstopped by hand, while the file changes the reason: a reason needs Stoppet Ja.
    export = {"stopped": True, "stop_reason": "drawing_issue"}
    current = {"stopped": False, "stop_reason": None}
    row = stop_row(export, current, {"stopped": "Ja", "stop_reason": "Mangler materiale"})
    assert [value.field for value in row.conflicts[0].fields] == ["stopped", "stop_reason"]

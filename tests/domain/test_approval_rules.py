"""AD-3, AD-4, FR-24: the fingerprint, the snapshot's values and the flag decision."""

from dataclasses import replace

import pytest

from pts.domain.approval import fingerprint
from pts.domain.cells import CellKind, RawCell
from pts.domain.comparison import ImportEvaluation, Match, RowEvaluation, Write
from pts.domain.revisions import FlagDecision, approved_row_flag_decision
from pts.domain.row_rules import RuleResult
from pts.domain.warnings import reported_revision

ROW = RowEvaluation(2, "PTS-0001", Match.MATCHED)


def seen(row):
    return fingerprint(ImportEvaluation((row,)))


@pytest.mark.parametrize(
    "change",
    [
        {"closed": True},
        {"ignored_stop_reason": True},
        {"rejections": (RuleResult("R8", "weight_is_text"),)},
        {"warnings": (RuleResult("W11", "delayed"),)},
        {"writes": (Write("stopped", False, True),)},
        {"reported_revision": "B"},
    ],
    ids=lambda change: next(iter(change)),
)
def test_ad4_the_fingerprint_follows_everything_shown(change):
    assert seen(ROW) == seen(replace(ROW))
    assert seen(replace(ROW, **change)) != seen(ROW)


@pytest.mark.parametrize(
    ("reported", "rejected", "closed", "expected"),
    [
        ("B", False, False, FlagDecision.CLEARED),
        (" B ", False, False, FlagDecision.CLEARED),
        ("b", False, False, FlagDecision.SET),
        (None, False, False, FlagDecision.LEFT),
        ("A", True, False, FlagDecision.LEFT),
        ("A", False, True, FlagDecision.LEFT),
    ],
)
def test_fr24_flag_of_an_approved_row(reported, rejected, closed, expected):
    assert approved_row_flag_decision("B", reported, rejected, closed) is expected


def test_fr16_a_cell_that_is_no_text_still_reports_a_value():
    error = {"revision": RawCell(CellKind.ERROR, "#REF!")}
    assert reported_revision(error) == "#REF!"
    assert reported_revision({"revision": RawCell(CellKind.EMPTY)}) is None

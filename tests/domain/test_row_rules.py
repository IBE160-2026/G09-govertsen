"""FR-13: the row rejection rules R1, R2 and R5 to R9, through `evaluate_import`."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

import pytest

from pts.domain import row_rules
from pts.domain.cells import CellKind, RawCell
from pts.domain.comparison import EDITABLE_FIELDS, Write, evaluate_import

SUPPLIER = "Leverandør Test"


@dataclass(frozen=True)
class Row:
    row_number: int
    cells: dict


def text(value):
    return RawCell(CellKind.TEXT, value)


def number(value):
    return RawCell(CellKind.NUMBER, Decimal(value))


def formula(value):
    return RawCell(CellKind.FORMULA, value)


def job(job_id="PTS-0001", supplier=SUPPLIER):
    empty = {spec.key: None for spec in EDITABLE_FIELDS}
    return {**empty, "job_id": job_id, "supplier": supplier, "stopped": False}


def file_row(row_number=2, job_id="PTS-0001", **cells):
    return Row(row_number, {"job_id": text(job_id), **cells})


def evaluate(*rows, jobs=None, exported=None):
    jobs = {"PTS-0001": job()} if jobs is None else jobs
    exported = jobs if exported is None else exported
    return evaluate_import(rows, exported, jobs, SUPPLIER).rows


def rules(**cells):
    """The (rule, code) pairs of one row for job PTS-0001 with these cells."""
    (result,) = evaluate(file_row(**cells))
    assert result.rejected is bool(result.rejections)
    if result.rejected:
        assert result.writes == ()
    return [(found.rule, found.code) for found in result.rejections]


@pytest.mark.parametrize(
    ("cells", "expected"),
    [
        ({"stopped": text("Kanskje")}, [("R1", row_rules.UNKNOWN_STOPPED)]),
        ({"stopped": RawCell(CellKind.BOOL, True)}, [("R1", row_rules.UNKNOWN_STOPPED)]),
        ({"stopped": formula('="Ja"')}, [("R1", row_rules.UNKNOWN_STOPPED)]),
        ({"stop_reason": text("Ferie")}, [("R1", row_rules.UNKNOWN_STOP_REASON)]),
        (
            {"stopped": text("Nei"), "stop_reason": text("Ferie")},
            [("R1", row_rules.UNKNOWN_STOP_REASON)],
        ),
        (
            {"stopped": text("Ja"), "stop_reason": text("Ferie")},
            [("R1", row_rules.UNKNOWN_STOP_REASON)],  # not R2 as well
        ),
        ({"stopped": text("Ja")}, [("R2", row_rules.MISSING_STOP_REASON)]),
        (
            {"stopped": text("ja"), "stop_reason": text("Annet")},
            [("R2", row_rules.MISSING_OTHER_COMMENT)],
        ),
        (
            {"stopped": text("Ja"), "stop_reason": text("Annet"), "comment": text("  ")},
            [("R2", row_rules.MISSING_OTHER_COMMENT)],
        ),
        ({"stopped": text("Ja"), "stop_reason": text("Annet"), "comment": text("Sprekk")}, []),
        ({"stopped": text("Ja"), "stop_reason": text("Tegningsfeil")}, []),
        ({"stopped": text("Nei"), "stop_reason": text("Annet")}, []),
    ],
    ids=repr,
)
def test_r1_and_r2_stopped_and_stop_reason(cells, expected):
    assert rules(**cells) == expected


@pytest.mark.parametrize("key", ["material", "final_inspection", "expected_delivery_date"])
@pytest.mark.parametrize(
    "raw",
    [text("neste uke"), text("31.02.2026"), text("01.01.1999"), formula("=TODAY()"), number("5")],
    ids=repr,
)
def test_r5_an_invalid_date(key, raw):
    (result,) = evaluate(file_row(**{key: raw}))
    assert [(found.rule, found.values["field"]) for found in result.rejections] == [("R5", key)]
    assert result.rejections[0].values["value"] == raw


@pytest.mark.parametrize("value", ["24.11.2026", "2026-11-24"])
@pytest.mark.parametrize("key", ["welded", "expected_delivery_date"])
def test_r5_accepts_both_text_date_formats(key, value):
    (result,) = evaluate(file_row(**{key: text(value)}))
    assert not result.rejected
    assert result.writes == (Write(key, None, date(2026, 11, 24)),)


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        (number("0"), row_rules.WEIGHT_NOT_POSITIVE),
        (number("-5"), row_rules.WEIGHT_NOT_POSITIVE),
        (text("64,5"), row_rules.WEIGHT_IS_TEXT),
        (text("tung"), row_rules.WEIGHT_IS_TEXT),
        (formula("=60+4.5"), row_rules.WEIGHT_NOT_A_NUMBER),
        (RawCell(CellKind.BOOL, True), row_rules.WEIGHT_NOT_A_NUMBER),
    ],
    ids=repr,
)
def test_r8_a_weight_that_is_not_a_number_above_zero(raw, code):
    assert rules(weight=raw) == [("R8", code)]


def test_r8_accepts_a_small_positive_number():
    assert rules(weight=number("0.1")) == []


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        (text("x" * 1001), row_rules.COMMENT_TOO_LONG),
        (formula("=" + "x" * 1001), row_rules.COMMENT_TOO_LONG),
        (text("a\x07b"), row_rules.COMMENT_CONTROL_CHARACTER),
        (RawCell(CellKind.ERROR, "#REF!"), row_rules.COMMENT_NOT_TEXT),
        (RawCell(CellKind.DATE, date(2026, 11, 24)), row_rules.COMMENT_NOT_TEXT),
        (RawCell(CellKind.BOOL, False), row_rules.COMMENT_NOT_TEXT),
    ],
    ids=lambda value: repr(value)[:40],
)
def test_r9_a_comment_that_cannot_be_stored(raw, code):
    assert rules(comment=raw) == [("R9", code)]


@pytest.mark.parametrize(
    "raw",
    [text("x" * 1000), text("to\nlinjer\tog tab"), number("12"), formula("=1+1")],
    ids=lambda value: repr(value)[:40],
)
def test_r9_accepts_a_comment_that_can_be_stored(raw):
    assert rules(comment=raw) == []


def test_r9_a_too_long_comment_with_reason_annet_is_not_also_r2():
    cells = {"stopped": text("Ja"), "stop_reason": text("Annet"), "comment": text("x" * 1001)}
    assert rules(**cells) == [("R9", row_rules.COMMENT_TOO_LONG)]


@pytest.mark.parametrize(
    ("job_id", "jobs", "exported", "code"),
    [
        ("PTS-0099", {}, {}, row_rules.UNKNOWN_JOB),
        ("PTS-0001", {"PTS-0001": job(supplier="Leverandør Annen")}, {}, row_rules.OTHER_SUPPLIER),
        ("PTS-0001", {"PTS-0001": job()}, {}, row_rules.NOT_IN_EXPORT),
        ("  ", {}, {}, row_rules.NO_JOB_ID),
    ],
)
def test_r6_a_job_that_cannot_be_compared(job_id, jobs, exported, code):
    (result,) = evaluate(file_row(job_id=job_id), jobs=jobs, exported=exported)
    assert [(found.rule, found.code) for found in result.rejections] == [("R6", code)]


def test_value_rules_are_checked_also_on_a_row_that_fails_r6():
    (result,) = evaluate(file_row(job_id="PTS-0099", weight=number("0")))
    assert [found.rule for found in result.rejections] == ["R6", "R8"]


def test_r7_rejects_every_row_with_a_repeated_job_id():
    jobs = {"PTS-0001": job(), "PTS-0002": job("PTS-0002")}
    welded = text("24.11.2026")
    results = evaluate(
        file_row(2, "PTS-0001", welded=welded),
        file_row(3, "PTS-0002", welded=welded),
        file_row(4, " PTS-0001 "),
        jobs=jobs,
    )
    assert [result.rejected for result in results] == [True, False, True]
    for result in (results[0], results[2]):
        assert [(found.rule, found.values["rows"]) for found in result.rejections] == [
            ("R7", (2, 4))
        ]
        assert result.writes == ()
    assert results[1].writes == (Write("welded", None, date(2026, 11, 24)),)


def test_rows_without_a_job_id_are_not_duplicates_of_each_other():
    results = evaluate(file_row(2, ""), file_row(3, ""))
    assert [[found.rule for found in result.rejections] for result in results] == [["R6"], ["R6"]]


def test_all_broken_rules_of_a_row_are_listed_in_rule_order():
    cells = {
        "stopped": text("Kanskje"),
        "material": text("i går"),
        "weight": number("-1"),
        "comment": text("x" * 1001),
    }
    assert [rule for rule, _ in rules(**cells)] == ["R1", "R5", "R8", "R9"]

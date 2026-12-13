"""FR-6, FR-7, FR-8, AD-13, AD-15: supplier file rules without a database."""

from datetime import date
from decimal import Decimal

import pytest

from pts.domain.exports import export_row, export_sort_key, format_export_id
from pts.domain.fields import FIELDS, FILE_FIELDS, NEW_REVISION_NOTE, FileColumn
from pts.domain.jobs import is_open

FR7_HEADERS = [
    "Eksport-ID",
    "Eksportdato",
    "Jobb-ID",
    "Rom",
    "Tegningsnummer",
    "Revisjon",
    "Revisjonsmerknad",
    "Leverandør",
    "Frist",
    "Material",
    "Sveiset",
    "Kontrollert",
    "Sandblåst",
    "Malt",
    "Sluttkontroll",
    "Vekt (kg)",
    "Stoppet",
    "Årsak til stopp",
    "Forventet dato levert",
    "Kommentar / avviksbeskrivelse",
]


def test_fr7_file_columns_in_order_locked_then_editable():
    assert [spec.label for spec in FILE_FIELDS] == FR7_HEADERS
    columns = [spec.file_column for spec in FILE_FIELDS]
    assert columns == [FileColumn.LOCKED] * 9 + [FileColumn.EDITABLE] * 11
    assert "area" not in {spec.key for spec in FILE_FIELDS}


def test_ad6_file_only_columns_are_not_job_fields():
    job_keys = {spec.key for spec in FIELDS}
    assert {"export_id", "export_date", "revision_note"}.isdisjoint(job_keys)


@pytest.mark.parametrize(
    ("delivered", "closed", "expected"),
    [(None, False, True), (date(2026, 11, 20), False, False), (None, True, False)],
)
def test_ad15_open_means_not_delivered_and_not_closed_by_hand(delivered, closed, expected):
    assert is_open(delivered, closed) is expected


def test_export_id_format():
    assert format_export_id(date(2026, 12, 13), 1) == "EXP-20261213-0001"
    assert format_export_id(date(2026, 1, 5), 12345) == "EXP-20260105-12345"


def test_fr6_rows_sort_by_room_then_drawing_then_job_id_ignoring_case():
    jobs = [
        ("0102", "a", "PTS-0001"),
        ("0101", "B", "PTS-0002"),
        ("0101", "a", "PTS-0004"),
        ("0101", "A", "PTS-0003"),
        ("rom 1", "A", "PTS-0005"),
        ("Rom 1", "A", "PTS-0006"),
    ]
    ordered = sorted(jobs, key=lambda job: export_sort_key(*job))
    assert [job[2] for job in ordered] == [
        "PTS-0003",
        "PTS-0004",
        "PTS-0002",
        "PTS-0001",
        "PTS-0005",
        "PTS-0006",
    ]


def _job(**values):
    base = {spec.key: None for spec in FIELDS}
    base.update(
        job_id="PTS-0001",
        room="0101",
        area="Område A",
        drawing_number="DEMO-1001",
        revision="A",
        supplier="Leverandør Alfa",
        due_date=date(2026, 12, 9),
        stopped=False,
    )
    base.update(values)
    return base


def test_fr8_export_row_holds_canonical_values_in_file_order():
    row = export_row(
        _job(
            material=date(2026, 11, 18),
            welded=date(2026, 11, 20),
            weight=Decimal("42.5"),
            stopped=True,
            stop_reason="missing_material",
            comment="=SUM(A1)",
        ),
        "EXP-20261213-0001",
        date(2026, 12, 13),
    )
    assert list(row) == [spec.key for spec in FILE_FIELDS]
    assert row["export_id"] == "EXP-20261213-0001"
    assert row["export_date"] == date(2026, 12, 13)
    assert row["revision_note"] is None
    assert row["supplier"] == "Leverandør Alfa"
    assert (row["material"], row["welded"]) == (date(2026, 11, 18), date(2026, 11, 20))
    assert row["inspected"] is row["final_inspection"] is None
    assert row["weight"] == Decimal("42.5")
    assert row["stopped"] is True
    assert row["stop_reason"] == "missing_material"
    assert row["comment"] == "=SUM(A1)"
    assert "area" not in row


def test_ad13_empty_stopped_is_no():
    row = export_row(_job(stopped=None), "EXP-20261213-0001", date(2026, 12, 13))
    assert row["stopped"] is False


def test_fr10_marked_job_has_the_new_revision_note_unmarked_none():
    marked = export_row(_job(), "EXP-20261213-0001", date(2026, 12, 13), new_revision=True)
    unmarked = export_row(_job(), "EXP-20261213-0001", date(2026, 12, 13), new_revision=False)
    assert marked["revision_note"] == NEW_REVISION_NOTE == "NY REVISJON"
    assert unmarked["revision_note"] is None
    assert {k: v for k, v in marked.items() if k != "revision_note"} == {
        k: v for k, v in unmarked.items() if k != "revision_note"
    }

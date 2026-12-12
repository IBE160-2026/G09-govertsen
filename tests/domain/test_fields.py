"""AD-6, AD-13: the field registry and normalization of text and dates."""

from datetime import date, datetime

import pytest

from pts.domain.fields import (
    FIELDS,
    FIELDS_BY_KEY,
    INVALID,
    STAGE_KEYS,
    FieldType,
    FileColumn,
    normalize_date,
    normalize_text,
)


def test_registry_lists_the_job_fields_in_supplier_file_order():
    keys = [field.key for field in FIELDS]
    assert keys == [
        "job_id",
        "room",
        "area",
        "drawing_number",
        "revision",
        "supplier",
        "due_date",
        *STAGE_KEYS,
        "weight",
        "stopped",
    ]
    assert len(set(keys)) == len(keys)


def test_registry_has_the_norwegian_labels():
    labels = {field.key: field.label for field in FIELDS}
    assert labels["job_id"] == "Jobb-ID"
    assert labels["drawing_number"] == "Tegningsnummer"
    assert labels["due_date"] == "Frist"
    assert labels["welded"] == "Sveiset"
    assert labels["final_inspection"] == "Sluttkontroll"
    assert labels["weight"] == "Vekt (kg)"
    assert labels["stopped"] == "Stoppet"


def test_fr1_required_fields_and_optional_area():
    required = {key for key in ("room", "drawing_number", "revision", "supplier", "due_date")}
    assert all(FIELDS_BY_KEY[key].required for key in required)
    assert not FIELDS_BY_KEY["area"].required


def test_fr7_area_is_not_in_the_supplier_file_and_stages_are_editable():
    assert FIELDS_BY_KEY["area"].file_column is FileColumn.NONE
    assert FIELDS_BY_KEY["due_date"].file_column is FileColumn.LOCKED
    assert all(FIELDS_BY_KEY[key].file_column is FileColumn.EDITABLE for key in STAGE_KEYS)
    assert all(FIELDS_BY_KEY[key].type is FieldType.DATE for key in STAGE_KEYS)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("  Rom 1 ", "Rom 1"), ("", None), ("   ", None), (None, None), (12, INVALID)],
)
def test_normalize_text(raw, expected):
    assert normalize_text(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("27.11.2026", date(2026, 11, 27)),
        (" 27.11.2026 ", date(2026, 11, 27)),
        ("7.1.2026", date(2026, 1, 7)),
        ("2026-11-27", date(2026, 11, 27)),
        (date(2026, 11, 27), date(2026, 11, 27)),
        ("", None),
        ("  ", None),
        (None, None),
    ],
)
def test_normalize_date_accepts_norwegian_and_iso_dates(raw, expected):
    assert normalize_date(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "31.02.2026",
        "i morgen",
        "27.11.26",
        "27/11/2026",
        "2026-11-27T00:00",
        "2026-2-7",
        "00.11.2026",
        "27.13.2026",
        "٢٧.١١.٢٠٢٦",
        datetime(2026, 11, 27, 8, 0),
        46000,
    ],
)
def test_normalize_date_marks_invalid_values(raw):
    assert normalize_date(raw) is INVALID

"""AD-6, AD-13: the field registry and normalization of text and dates."""

from datetime import date, datetime
from decimal import Decimal

import pytest

from pts.domain.fields import (
    FIELDS,
    FIELDS_BY_KEY,
    INVALID,
    STAGE_KEYS,
    FieldType,
    FileColumn,
    canonical_from_text,
    canonical_to_text,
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
        "stop_reason",
        "expected_delivery_date",
        "comment",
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
    assert labels["stop_reason"] == "Årsak til stopp"
    assert labels["expected_delivery_date"] == "Forventet dato levert"
    assert labels["comment"] == "Kommentar / avviksbeskrivelse"


def test_fr7_editable_columns_end_with_stop_reason_expected_date_and_comment():
    editable = [field.key for field in FIELDS if field.file_column is FileColumn.EDITABLE]
    assert editable == [
        *STAGE_KEYS,
        "weight",
        "stopped",
        "stop_reason",
        "expected_delivery_date",
        "comment",
    ]
    assert FIELDS_BY_KEY["stop_reason"].type is FieldType.CHOICE
    assert FIELDS_BY_KEY["stop_reason"].choices == (
        "drawing_issue",
        "missing_material",
        "check_requested",
        "other",
    )
    assert FIELDS_BY_KEY["expected_delivery_date"].type is FieldType.DATE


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


@pytest.mark.parametrize(
    ("field_type", "value", "text"),
    [
        (FieldType.DATE, date(2026, 12, 7), "2026-12-07"),
        (FieldType.DECIMAL, Decimal("42.5"), "42.5"),
        (FieldType.YES_NO, True, "true"),
        (FieldType.YES_NO, False, "false"),
        (FieldType.CHOICE, "missing_material", "missing_material"),
        (FieldType.TEXT, "Sveis på feil side", "Sveis på feil side"),
        (FieldType.DATE, None, None),
    ],
)
def test_ad13_history_text_round_trips_canonical_values(field_type, value, text):
    assert canonical_to_text(value) == text
    assert canonical_from_text(field_type, text) == value


@pytest.mark.parametrize(
    ("field_type", "text"), [(FieldType.DATE, "i går"), (FieldType.DECIMAL, "mye")]
)
def test_ad13_history_text_that_does_not_fit_is_kept(field_type, text):
    assert canonical_from_text(field_type, text) == text

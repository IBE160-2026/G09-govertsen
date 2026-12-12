"""FR-1: checking and normalizing a new job, without a database (AD-1)."""

from datetime import date

import pytest

from pts.domain.jobs import (
    INVALID_DATE,
    INVALID_VALUE,
    REQUIRED,
    UNKNOWN_SUPPLIER,
    NewJob,
    format_job_id,
    validate_new_job,
)

SUPPLIER_IDS = {1, 2, 3}
VALID = {
    "room": "Rom 101",
    "area": "",
    "drawing_number": "DEMO-1001",
    "revision": "A",
    "supplier": "2",
    "due_date": "27.11.2026",
}


def test_fr1_valid_form_gives_a_normalized_job():
    result = validate_new_job({**VALID, "room": " Rom 101 "}, SUPPLIER_IDS)
    assert result.ok
    assert result.job == NewJob(
        room="Rom 101",
        area=None,
        drawing_number="DEMO-1001",
        revision="A",
        supplier_id=2,
        due_date=date(2026, 11, 27),
    )


def test_fr1_area_is_kept_when_given():
    assert validate_new_job({**VALID, "area": "Dekk 3"}, SUPPLIER_IDS).job.area == "Dekk 3"


def test_fr1_iso_due_date_is_accepted():
    result = validate_new_job({**VALID, "due_date": "2026-11-27"}, SUPPLIER_IDS)
    assert result.job.due_date == date(2026, 11, 27)


@pytest.mark.parametrize("key", ["room", "drawing_number", "revision", "supplier", "due_date"])
@pytest.mark.parametrize("value", ["", "   ", None])
def test_fr1_missing_required_field_is_named(key, value):
    raw = {**VALID, key: value}
    if value is None:
        del raw[key]
    result = validate_new_job(raw, SUPPLIER_IDS)
    assert not result.ok
    assert result.job is None
    assert result.errors == {key: REQUIRED}


def test_fr1_every_missing_field_gets_its_own_error():
    result = validate_new_job({}, SUPPLIER_IDS)
    assert result.errors == {
        "room": REQUIRED,
        "drawing_number": REQUIRED,
        "revision": REQUIRED,
        "supplier": REQUIRED,
        "due_date": REQUIRED,
    }


@pytest.mark.parametrize("due_date", ["31.02.2026", "i morgen"])
def test_fr1_due_date_must_be_a_valid_date(due_date):
    result = validate_new_job({**VALID, "due_date": due_date}, SUPPLIER_IDS)
    assert result.errors == {"due_date": INVALID_DATE}


@pytest.mark.parametrize("supplier", ["99", "abc", "-1", "1.0", "²"])
def test_fr1_supplier_must_be_known(supplier):
    result = validate_new_job({**VALID, "supplier": supplier}, SUPPLIER_IDS)
    assert result.errors == {"supplier": UNKNOWN_SUPPLIER}


def test_ad6_a_non_text_value_is_invalid_not_empty():
    result = validate_new_job({**VALID, "area": 5}, SUPPLIER_IDS)
    assert result.errors == {"area": INVALID_VALUE}


@pytest.mark.parametrize(
    ("number", "job_id"), [(1, "PTS-0001"), (42, "PTS-0042"), (12345, "PTS-12345")]
)
def test_job_id_format(number, job_id):
    assert format_job_id(number) == job_id


def test_fr1_a_very_long_digit_string_is_an_unknown_supplier():
    for supplier in ("1" * 19, "9" * 5000):
        result = validate_new_job({**VALID, "supplier": supplier}, SUPPLIER_IDS)
        assert result.errors == {"supplier": UNKNOWN_SUPPLIER}

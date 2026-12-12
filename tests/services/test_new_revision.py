"""FR-3, FR-24, AD-2: the register-new-revision use case."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from pts.db.tables import HistoryEntry, Job
from pts.services.errors import AppError
from pts.services.jobs import (
    INVALID_REVISION,
    UNKNOWN_JOB,
    create_job,
    register_new_revision,
)
from pts.services.seed import init_database

USER = "Planlegger (demo)"
VALID = {
    "room": "Rom 101",
    "area": "Område A",
    "drawing_number": "DEMO-1001",
    "revision": "B",
    "supplier": "1",
    "due_date": "09.12.2026",
}
STAGE_DATES = {
    "material": date(2026, 11, 2),
    "welded": date(2026, 11, 5),
    "inspected": date(2026, 11, 9),
    "blasted": date(2026, 11, 12),
    "painted": date(2026, 11, 16),
    "final_inspection": date(2026, 11, 20),
}


@pytest.fixture
def sessions(settings):
    sessions = init_database(settings)
    yield sessions
    sessions.kw["bind"].dispose()


@pytest.fixture
def job_id(sessions) -> str:
    with sessions() as session:
        return create_job(session, VALID, USER)


def set_job(sessions, job_id, **values):
    with sessions.begin() as session:
        job = session.get(Job, job_id)
        for key, value in values.items():
            setattr(job, key, value)


def row(sessions, job_id) -> dict[str, object]:
    with sessions() as session:
        job = session.get(Job, job_id)
        return {column.key: getattr(job, column.key) for column in Job.__table__.columns}


def register(sessions, job_id, raw) -> bool:
    with sessions() as session:
        return register_new_revision(session, job_id, raw, USER)


def history_count(sessions) -> int:
    with sessions() as session:
        return session.scalar(select(func.count()).select_from(HistoryEntry))


def test_fr3_new_revision_sets_mark_clears_flag_and_changes_nothing_else(sessions, job_id):
    set_job(
        sessions,
        job_id,
        revision_mismatch_flag=True,
        weight=Decimal("42.5"),
        stopped=True,
        stop_reason="missing_material",
        expected_delivery_date=date(2026, 12, 7),
        comment="Venter på plater",
        **STAGE_DATES,
    )
    before = row(sessions, job_id)
    assert register(sessions, job_id, "C") is True
    after = row(sessions, job_id)
    assert after["revision"] == "C"
    assert after["new_revision_mark"] is True
    assert after["revision_mismatch_flag"] is False
    changed = {"revision", "new_revision_mark", "revision_mismatch_flag"}
    assert {k: v for k, v in after.items() if k not in changed} == {
        k: v for k, v in before.items() if k not in changed
    }
    assert {key: after[key] for key in STAGE_DATES} == STAGE_DATES
    assert history_count(sessions) == 0


@pytest.mark.parametrize("raw", ["B", " B "])
def test_fr3_same_revision_changes_nothing(sessions, job_id, raw, settings):
    set_job(sessions, job_id, revision_mismatch_flag=True)
    before_row = row(sessions, job_id)
    before_file = settings.database_path.read_bytes()
    assert register(sessions, job_id, raw) is False
    assert row(sessions, job_id) == before_row
    assert row(sessions, job_id)["new_revision_mark"] is False
    assert settings.database_path.read_bytes() == before_file


def test_fr3_same_revision_keeps_an_existing_mark(sessions, job_id):
    register(sessions, job_id, "C")
    before = row(sessions, job_id)
    assert register(sessions, job_id, "C") is False
    after = row(sessions, job_id)
    assert after == before
    assert (after["revision"], after["new_revision_mark"]) == ("C", True)


def test_fr3_padded_new_revision_is_stored_trimmed(sessions, job_id):
    assert register(sessions, job_id, "  C  ") is True
    assert row(sessions, job_id)["revision"] == "C"


def test_fr24_new_revision_does_not_raise_the_mismatch_flag(sessions, job_id):
    register(sessions, job_id, "C")
    assert row(sessions, job_id)["revision_mismatch_flag"] is False


def test_fr24_scenario_flag_set_then_new_revision_d(sessions, job_id):
    set_job(sessions, job_id, revision="C", revision_mismatch_flag=True)
    register(sessions, job_id, "D")
    after = row(sessions, job_id)
    assert (after["revision"], after["new_revision_mark"]) == ("D", True)
    assert after["revision_mismatch_flag"] is False


@pytest.mark.parametrize("raw", ["", "   "])
def test_fr3_empty_revision_is_refused_and_nothing_is_stored(sessions, job_id, raw, settings):
    before = settings.database_path.read_bytes()
    with pytest.raises(AppError) as raised:
        register(sessions, job_id, raw)
    assert raised.value.code == INVALID_REVISION
    assert raised.value.field_errors == {"revision": "required"}
    assert settings.database_path.read_bytes() == before


@pytest.mark.parametrize("unknown", ["PTS-9999", "xyz", ""])
def test_fr3_unknown_job_is_refused(sessions, job_id, unknown):
    with pytest.raises(AppError) as raised:
        register(sessions, unknown, "C")
    assert raised.value.code == UNKNOWN_JOB
    assert row(sessions, job_id)["revision"] == "B"

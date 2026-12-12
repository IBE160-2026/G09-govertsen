"""FR-5, AD-15, AD-2: reading one job with its history; the old-schema check at startup."""

from datetime import date, datetime
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, text

from pts.db.tables import HistoryEntry, Job
from pts.domain.fields import FIELDS, STAGE_KEYS
from pts.services.errors import AppError
from pts.services.jobs import create_job, get_job_detail
from pts.services.seed import NOT_A_DATABASE, OLD_SCHEMA, init_database

USER = "Planlegger (demo)"
VALID = {
    "room": "Rom 101",
    "area": "",
    "drawing_number": "DEMO-1001",
    "revision": "A",
    "supplier": "1",
    "due_date": "09.12.2026",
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


def _history(seq, time, field, old, new, source="import"):
    return HistoryEntry(
        seq=seq,
        job_id="PTS-0001",
        source=source,
        import_id=None,
        user=USER,
        time=time,
        field=field,
        old_value=old,
        new_value=new,
    )


def test_fr5_new_job_detail_has_every_field_and_no_history(sessions, job_id):
    with sessions() as session:
        detail = get_job_detail(session, job_id)
    assert set(detail.values) == {spec.key for spec in FIELDS}
    assert detail.values["job_id"] == "PTS-0001"
    assert detail.values["supplier"] == "Leverandør Alfa"
    assert detail.values["area"] is None
    assert detail.values["due_date"] == date(2026, 12, 9)
    assert all(detail.values[key] is None for key in STAGE_KEYS)
    assert detail.values["stopped"] is False
    assert detail.active_stage == "material"
    assert detail.last_export_date is None
    assert detail.history == []


def test_fr5_detail_reads_the_new_columns(sessions, job_id):
    with sessions.begin() as session:
        job = session.get(Job, job_id)
        job.weight = Decimal("42.5")
        job.stopped = True
        job.stop_reason = "missing_material"
        job.expected_delivery_date = date(2026, 12, 7)
        job.comment = "Venter på plater"
        job.material = job.welded = date(2026, 11, 20)
    with sessions() as session:
        detail = get_job_detail(session, job_id)
    assert detail.values["weight"] == Decimal("42.5")
    assert detail.values["stop_reason"] == "missing_material"
    assert detail.values["expected_delivery_date"] == date(2026, 12, 7)
    assert detail.values["comment"] == "Venter på plater"
    assert detail.active_stage == "inspected"


def test_fr5_history_is_newest_first_by_sequence_number(sessions, job_id):
    # The times are out of order on purpose: the sequence number decides (AD-15).
    with sessions.begin() as session:
        session.add_all(
            [
                _history(1, datetime(2026, 11, 25, 9, 0), "material", None, "2026-11-20"),
                _history(2, datetime(2026, 11, 24, 9, 0), "welded", None, "2026-11-22"),
                _history(3, datetime(2026, 11, 26, 9, 0), "stopped", "false", "true"),
            ]
        )
    with sessions() as session:
        detail = get_job_detail(session, job_id)
    assert [item.seq for item in detail.history] == [3, 2, 1]
    assert [item.field for item in detail.history] == ["stopped", "welded", "material"]
    newest = detail.history[0]
    assert (newest.user, newest.source, newest.old_value, newest.new_value) == (
        USER,
        "import",
        "false",
        "true",
    )


@pytest.mark.parametrize("unknown", ["PTS-9999", "xyz", ""])
def test_fr5_unknown_job_gives_none(sessions, job_id, unknown):
    with sessions() as session:
        assert get_job_detail(session, unknown) is None


def test_ad2_reading_a_job_writes_nothing(sessions, job_id, settings):
    before = settings.database_path.read_bytes()
    with sessions() as session:
        get_job_detail(session, job_id)
    assert settings.database_path.read_bytes() == before


def _old_database(settings):
    """A database as Story 1.2 left it: the job table without the newer columns."""
    settings.data_dir.mkdir()
    engine = create_engine(f"sqlite:///{settings.database_path}")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE supplier (id INTEGER PRIMARY KEY, name VARCHAR)"))
        connection.execute(text("CREATE TABLE job (job_id VARCHAR PRIMARY KEY, room VARCHAR)"))
        connection.execute(
            text("CREATE TABLE sequence (name VARCHAR PRIMARY KEY, last_value INTEGER)")
        )
        connection.execute(text("INSERT INTO sequence VALUES ('job', 7)"))
    engine.dispose()


def test_old_schema_is_refused_and_the_file_is_left_unchanged(settings):
    _old_database(settings)
    before = settings.database_path.read_bytes()
    with pytest.raises(AppError) as raised:
        init_database(settings)
    assert raised.value.code == OLD_SCHEMA
    assert settings.database_path.read_bytes() == before
    assert sorted(path.name for path in settings.data_dir.iterdir()) == ["pts.sqlite3"]


def test_table_with_an_extra_column_is_refused_and_left_unchanged(settings, sessions):
    sessions.kw["bind"].dispose()
    engine = create_engine(f"sqlite:///{settings.database_path}")
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE job ADD COLUMN later_field VARCHAR"))
    engine.dispose()
    before = settings.database_path.read_bytes()
    with pytest.raises(AppError) as raised:
        init_database(settings)
    assert raised.value.code == OLD_SCHEMA
    assert settings.database_path.read_bytes() == before


def test_file_that_is_not_a_database_is_refused_and_left_unchanged(settings):
    settings.data_dir.mkdir()
    settings.database_path.write_bytes(b"not a database, just text" * 100)
    before = settings.database_path.read_bytes()
    with pytest.raises(AppError) as raised:
        init_database(settings)
    assert raised.value.code == NOT_A_DATABASE
    assert settings.database_path.read_bytes() == before
    assert sorted(path.name for path in settings.data_dir.iterdir()) == ["pts.sqlite3"]


def test_current_schema_with_a_missing_table_is_accepted(settings, sessions):
    sessions.kw["bind"].dispose()
    engine = create_engine(f"sqlite:///{settings.database_path}")
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE history_entry"))
    engine.dispose()
    again = init_database(settings)
    try:
        with again() as session:
            assert create_job(session, VALID, USER) == "PTS-0001"
    finally:
        again.kw["bind"].dispose()

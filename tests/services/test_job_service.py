"""FR-1, FR-26, AD-2, AD-16: creating jobs and seeding, on a temporary SQLite file."""

from datetime import date

import pytest
from sqlalchemy import func, inspect, select

import pts.services.seed as seed_module
from pts.db.tables import Job, Supplier, create_tables, make_engine
from pts.domain.fields import FIELDS, STAGE_KEYS
from pts.domain.jobs import REQUIRED, UNKNOWN_SUPPLIER
from pts.services.errors import AppError
from pts.services.jobs import INVALID_JOB, create_job
from pts.services.seed import DEMO_JOBS, SUPPLIERS, init_database, reset_database
from pts.settings import Settings

USER = "Planlegger (demo)"
VALID = {
    "room": "Rom 101",
    "area": "",
    "drawing_number": "DEMO-1001",
    "revision": "A",
    "supplier": "1",
    "due_date": "27.11.2026",
}


@pytest.fixture
def sessions(settings):
    sessions = init_database(settings)
    yield sessions
    sessions.kw["bind"].dispose()


def _jobs(sessions) -> list[Job]:
    with sessions() as session:
        return list(session.scalars(select(Job).order_by(Job.job_id)))


def test_fr1_create_stores_an_open_job_without_stage_dates(sessions):
    with sessions() as session:
        job_id = create_job(session, VALID, USER)
    assert job_id == "PTS-0001"
    [job] = _jobs(sessions)
    assert (job.job_id, job.room, job.area, job.drawing_number, job.revision) == (
        "PTS-0001",
        "Rom 101",
        None,
        "DEMO-1001",
        "A",
    )
    assert job.supplier_id == 1
    assert job.due_date == date(2026, 11, 27)
    assert all(getattr(job, key) is None for key in STAGE_KEYS)
    assert job.stopped is False
    assert job.weight is None
    assert job.delivered_date is None
    assert job.closed_by_hand is False
    assert job.new_revision_mark is False
    assert job.revision_mismatch_flag is False
    assert job.created_by == USER


def test_fr1_next_job_id_is_never_reused(sessions):
    with sessions() as session:
        first = create_job(session, VALID, USER)
        second = create_job(session, VALID, USER)
    assert (first, second) == ("PTS-0001", "PTS-0002")


def test_fr1_same_drawing_number_gets_its_own_job_id(sessions):
    with sessions() as session:
        create_job(session, VALID, USER)
        second = create_job(session, {**VALID, "supplier": "3"}, USER)
    assert second == "PTS-0002"
    assert [job.drawing_number for job in _jobs(sessions)] == ["DEMO-1001", "DEMO-1001"]


def test_fr1_invalid_job_stores_nothing_and_uses_no_job_id(sessions):
    with sessions() as session:
        with pytest.raises(AppError) as raised:
            create_job(session, {**VALID, "room": " ", "supplier": "99"}, USER)
        assert raised.value.code == INVALID_JOB
        assert raised.value.field_errors == {"room": REQUIRED, "supplier": UNKNOWN_SUPPLIER}
        assert _jobs(sessions) == []
        assert create_job(session, VALID, USER) == "PTS-0001"


def test_fr26_first_start_creates_tables_and_seeds_three_suppliers(settings):
    assert not settings.database_path.exists()
    sessions = init_database(settings)
    try:
        assert settings.database_path.is_file()
        with sessions() as session:
            suppliers = session.execute(select(Supplier.id, Supplier.name).order_by(Supplier.id))
            assert [tuple(row) for row in suppliers] == list(SUPPLIERS)
    finally:
        sessions.kw["bind"].dispose()


def test_fr26_existing_database_is_not_seeded_again(sessions, settings):
    with sessions() as session:
        create_job(session, VALID, USER)
    again = init_database(settings)
    try:
        with again() as session:
            assert session.scalar(select(func.count()).select_from(Supplier)) == len(SUPPLIERS)
        with again() as session:
            assert create_job(session, VALID, USER) == "PTS-0002"
    finally:
        again.kw["bind"].dispose()


def test_fr26_reset_recreates_the_seed_and_restarts_job_ids(sessions, settings):
    with sessions() as session:
        create_job(session, {**VALID, "drawing_number": "DEMO-9999"}, USER)
    sessions.kw["bind"].dispose()
    reset_database(settings)
    fresh = init_database(settings)
    try:
        # Only the demo jobs: the job created before the reset is gone.
        assert [job.job_id for job in _jobs(fresh)] == [demo.job_id for demo in DEMO_JOBS]
        assert "DEMO-9999" not in {job.drawing_number for job in _jobs(fresh)}
        with fresh() as session:
            assert session.scalar(select(func.count()).select_from(Supplier)) == len(SUPPLIERS)
        with fresh() as session:
            assert create_job(session, VALID, USER) == f"PTS-{len(DEMO_JOBS) + 1:04d}"
    finally:
        fresh.kw["bind"].dispose()


def test_ad6_job_table_has_a_column_for_every_registry_field(sessions):
    columns = {column["name"] for column in inspect(sessions.kw["bind"]).get_columns("job")}
    expected = {"supplier_id" if f.key == "supplier" else f.key for f in FIELDS}
    assert expected <= columns
    assert {"new_revision_mark", "revision_mismatch_flag", "delivered_date", "closed_by_hand"} <= (
        columns
    )


def test_database_lives_in_the_configured_data_folder(tmp_path):
    settings = Settings(data_dir=tmp_path / "elsewhere" / "data")
    init_database(settings).kw["bind"].dispose()
    assert (tmp_path / "elsewhere" / "data" / "pts.sqlite3").is_file()


def _supplier_count(sessions) -> int:
    with sessions() as session:
        return session.scalar(select(func.count()).select_from(Supplier))


def test_fr26_database_file_without_seed_is_seeded_on_next_start(settings):
    settings.data_dir.mkdir()
    engine = make_engine(settings.database_path)
    create_tables(engine)  # first start stopped after the tables, before the seed
    engine.dispose()
    sessions = init_database(settings)
    try:
        assert _supplier_count(sessions) == len(SUPPLIERS)
        with sessions() as session:
            assert create_job(session, VALID, USER) == "PTS-0001"
    finally:
        sessions.kw["bind"].dispose()


def test_fr26_failed_first_seed_leaves_no_file_and_next_start_seeds(settings, monkeypatch):
    def failing_seed(session):
        raise RuntimeError("seed failed")

    with monkeypatch.context() as patch:
        patch.setattr(seed_module, "seed", failing_seed)
        with pytest.raises(RuntimeError):
            init_database(settings)
    assert list(settings.data_dir.iterdir()) == []
    sessions = init_database(settings)
    try:
        assert _supplier_count(sessions) == len(SUPPLIERS)
    finally:
        sessions.kw["bind"].dispose()


def test_fr26_reset_removes_leftover_sqlite_files(settings):
    init_database(settings).kw["bind"].dispose()
    path = settings.database_path
    leftovers = [path.with_name(path.name + suffix) for suffix in ("-journal", "-wal", "-shm")]
    for leftover in leftovers:
        leftover.write_bytes(b"stale")
    reset_database(settings)
    assert not any(leftover.exists() for leftover in leftovers)
    sessions = init_database(settings)
    try:
        assert _supplier_count(sessions) == len(SUPPLIERS)
    finally:
        sessions.kw["bind"].dispose()

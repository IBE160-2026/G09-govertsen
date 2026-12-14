"""Demo data and database setup (PRD FR-26, AD-16). Fictional suppliers and jobs only."""

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path

from sqlalchemy import Engine, inspect, select, text
from sqlalchemy.exc import DatabaseError
from sqlalchemy.orm import Session, sessionmaker

from pts.clock import Clock
from pts.db.tables import (
    EXPORT_SEQUENCE,
    JOB_SEQUENCE,
    Base,
    Job,
    Sequence,
    Supplier,
    create_tables,
    make_engine,
)
from pts.domain.fields import FIELDS_BY_KEY, STAGE_KEYS, FileColumn
from pts.services.errors import AppError
from pts.services.exports import generate_supplier_file
from pts.services.jobs import create_job, register_new_revision
from pts.settings import Settings

# Fixed IDs, so seeded data and later example files always agree.
ALFA, BETA, GAMMA = 1, 2, 3
SUPPLIERS = ((ALFA, "Leverandør Alfa"), (BETA, "Leverandør Beta"), (GAMMA, "Leverandør Gamma"))

# The demo date the seed data is made for: the seeded exports lie before it, and
# `demo_today = 2026-11-27` in `pts.toml` shows the data as on that day. Tests fix it too.
DEMO_TODAY = date(2026, 11, 27)
# Seeded exports are made at noon on their export date.
EXPORT_TIME = time(12, 0)

logger = logging.getLogger("pts")


@dataclass(frozen=True)
class DemoJob:
    """A demo job as the planner creates it. `job_id` is the ID it must get."""

    job_id: str
    supplier_id: int
    room: str
    area: str | None
    drawing_number: str
    revision: str
    due_date: date


# The demo jobs, created in this order on an empty database (FR-26). Fictional only.
DEMO_JOBS = (
    DemoJob("PTS-0001", ALFA, "0101", "Område A", "DEMO-1001", "A", date(2026, 12, 4)),
    DemoJob("PTS-0002", ALFA, "0101", "Område A", "DEMO-1002", "B", date(2026, 12, 11)),
    DemoJob("PTS-0003", ALFA, "0102", "Område A", "DEMO-1003", "A", date(2026, 12, 18)),
    DemoJob("PTS-0004", ALFA, "0205", "Område B", "DEMO-2001", "C", date(2026, 11, 27)),
    DemoJob("PTS-0005", ALFA, "0205", "Område B", "DEMO-2002", "A", date(2026, 12, 9)),
    DemoJob("PTS-0006", ALFA, "0310", None, "DEMO-3001", "A", date(2026, 12, 16)),
    DemoJob("PTS-0007", BETA, "0102", "Område A", "DEMO-1004", "A", date(2026, 12, 2)),
    DemoJob("PTS-0008", BETA, "0310", "Område B", "DEMO-3002", "B", date(2026, 12, 14)),
    DemoJob("PTS-0009", BETA, "0311", "Område B", "DEMO-3003", "A", date(2026, 12, 21)),
    DemoJob("PTS-0010", GAMMA, "0101", "Område A", "DEMO-1005", "A", date(2027, 1, 8)),
    DemoJob("PTS-0011", GAMMA, "0412", None, "DEMO-4001", "A", date(2027, 1, 15)),
    # Created after the seeded exports, so no export or example file holds them.
    DemoJob("PTS-0012", GAMMA, "0101", "Område A", "DEMO-1006", "A", date(2026, 11, 20)),
    DemoJob("PTS-0013", GAMMA, "0205", "Område B", "DEMO-2003", "B", date(2026, 12, 18)),
    DemoJob("PTS-0014", GAMMA, "0311", "Område B", "DEMO-3004", "A", date(2026, 12, 8)),
    DemoJob("PTS-0015", GAMMA, "0412", None, "DEMO-4002", "A", date(2026, 12, 4)),
    DemoJob("PTS-0016", ALFA, "0102", "Område A", "DEMO-1007", "A", date(2026, 11, 13)),
    DemoJob("PTS-0017", BETA, "0310", "Område B", "DEMO-3005", "B", date(2026, 11, 20)),
)
# The first jobs of DEMO_JOBS exist when the exports are made.
EXPORTED_JOB_COUNT = 11

# Supplier-reported values by Job ID and registry key, set by the seed because no import
# writes them yet. The first set is in place before the first exports, the second before
# Alfa's latest export.
FIRST_VALUES: dict[str, dict[str, object]] = {
    "PTS-0001": {
        "material": date(2026, 11, 2),
        "welded": date(2026, 11, 5),
        "weight": Decimal("125.5"),
    },
    "PTS-0002": {"material": date(2026, 11, 3)},
    "PTS-0004": {
        "material": date(2026, 11, 1),
        "welded": date(2026, 11, 4),
        "weight": Decimal("310"),
    },
    "PTS-0005": {
        "material": date(2026, 11, 4),
        "stopped": True,
        "stop_reason": "drawing_issue",
    },
    "PTS-0007": {
        "material": date(2026, 11, 2),
        "welded": date(2026, 11, 9),
        "weight": Decimal("88.25"),
    },
    "PTS-0008": {"material": date(2026, 11, 10)},
    "PTS-0009": {
        "stopped": True,
        "stop_reason": "other",
        "comment": "Venter på avklaring av sveisemetode.",
    },
}
SECOND_VALUES: dict[str, dict[str, object]] = {
    "PTS-0004": {"inspected": date(2026, 11, 10), "blasted": date(2026, 11, 12)},
    "PTS-0006": {"expected_delivery_date": date(2026, 12, 14)},
}


def _stages(*days: int) -> dict[str, object]:
    """Stage dates in November 2026 for the first stages, in stage order."""
    return {key: date(2026, 11, day) for key, day in zip(STAGE_KEYS, days, strict=False)}


LATER_VALUES: dict[str, dict[str, object]] = {
    "PTS-0012": _stages(16),
    "PTS-0013": _stages(9, 17, 23) | {"weight": Decimal("42")},
    "PTS-0014": _stages(2, 9, 13, 18, 24) | {"weight": Decimal("215.75")},
    "PTS-0015": _stages(2, 6, 11, 16, 20, 25) | {"weight": Decimal("67.5")},
    "PTS-0016": _stages(2, 3, 4, 5, 6, 9) | {"weight": Decimal("150")},
    "PTS-0017": _stages(3, 5, 9, 11, 13, 17) | {"weight": Decimal("98.5")},
}
# Marks that only a delivery or an approved import would set.
LATER_STATE: dict[str, dict[str, object]] = {
    "PTS-0013": {"revision_mismatch_flag": True},
    "PTS-0016": {"delivered_date": date(2026, 11, 11)},
    "PTS-0017": {"delivered_date": date(2026, 11, 19)},
}


@dataclass(frozen=True)
class DemoExport:
    """A demo supplier file. `export_id` is the ID it must get on its `export_date`."""

    export_id: str
    supplier_id: int
    export_date: date


ALFA_FIRST_EXPORT = DemoExport("EXP-20261106-0001", ALFA, date(2026, 11, 6))
BETA_EXPORT = DemoExport("EXP-20261113-0002", BETA, date(2026, 11, 13))
# Alfa's latest export: `testdata/valid.xlsx` is made from its file.
ALFA_LATEST_EXPORT = DemoExport("EXP-20261120-0003", ALFA, date(2026, 11, 20))

# A Beta job gets a new revision after Beta's export, so it carries the new-revision mark.
NEW_REVISION_JOB, NEW_REVISION = "PTS-0008", "C"

# Sequences this version needs; a database seeded without one of them is old.
REQUIRED_SEQUENCES = {JOB_SEQUENCE, EXPORT_SEQUENCE}

# The database's tables differ from this version of PTS. There are no migrations in v1.
OLD_SCHEMA = "old_schema"
# The database file is not an SQLite database, for example a damaged file.
NOT_A_DATABASE = "not_a_database"


def seed(session: Session) -> None:
    """Load the demo suppliers and set the sequences so the next job is PTS-0001 and the
    next export number is 0001.

    Runs on an empty database, in one transaction.
    """
    with session.begin():
        session.add_all(Supplier(id=supplier_id, name=name) for supplier_id, name in SUPPLIERS)
        session.merge(Sequence(name=JOB_SEQUENCE, last_value=0))
        session.merge(Sequence(name=EXPORT_SEQUENCE, last_value=0))


def seed_demo(session: Session, settings: Settings) -> None:
    """Load the demo jobs and exports through the production use cases (FR-26, AD-16).

    Runs after `seed` on an empty database, with the planner as the user. Every job and
    export must get its fixed ID; the sequences then continue after them. The stage dates
    and other supplier values are written here directly, because no import writes them
    yet. Each step is its own transaction: on failure the caller deletes the database.
    """
    user = settings.user_name

    def create(demo: DemoJob) -> None:
        job_id = create_job(
            session,
            {
                "room": demo.room,
                "area": demo.area or "",
                "drawing_number": demo.drawing_number,
                "revision": demo.revision,
                "supplier": str(demo.supplier_id),
                "due_date": f"{demo.due_date:%d.%m.%Y}",
            },
            user,
        )
        _expect_id(job_id, demo.job_id)

    for demo in DEMO_JOBS[:EXPORTED_JOB_COUNT]:
        create(demo)
    _set_supplier_values(session, FIRST_VALUES)
    _export(session, settings, ALFA_FIRST_EXPORT)
    _export(session, settings, BETA_EXPORT)
    _set_supplier_values(session, SECOND_VALUES)
    _export(session, settings, ALFA_LATEST_EXPORT)
    if not register_new_revision(session, NEW_REVISION_JOB, NEW_REVISION, user):
        raise RuntimeError(f"seed: {NEW_REVISION_JOB} got no new revision")
    for demo in DEMO_JOBS[EXPORTED_JOB_COUNT:]:
        create(demo)
    _set_supplier_values(session, LATER_VALUES)
    with session.begin():
        for job_id, state in LATER_STATE.items():
            job = session.get(Job, job_id)
            for key, value in state.items():
                setattr(job, key, value)


def _expect_id(actual: str, expected: str) -> None:
    if actual != expected:
        raise RuntimeError(f"seed: got {actual}, expected {expected}; the database was not empty")


def _set_supplier_values(session: Session, values: Mapping[str, Mapping[str, object]]) -> None:
    """Write supplier-reported values (editable file columns only) in one transaction.

    The values are fixed; a test checks them against the domain rules.
    """
    with session.begin():
        for job_id, fields in values.items():
            job = session.get(Job, job_id)
            if job is None:
                raise RuntimeError(f"seed: no job {job_id}")
            for key, value in fields.items():
                spec = FIELDS_BY_KEY.get(key)
                if spec is None or spec.file_column is not FileColumn.EDITABLE:
                    raise RuntimeError(f"seed: {key} is not a supplier-reported field")
                setattr(job, key, value)


def _export(session: Session, settings: Settings, demo: DemoExport) -> None:
    clock = Clock(demo.export_date, datetime.combine(demo.export_date, EXPORT_TIME))
    result = generate_supplier_file(session, demo.supplier_id, settings, clock, settings.user_name)
    _expect_id(result.export_id, demo.export_id)


def _is_seeded(engine: Engine) -> bool:
    with Session(engine) as session:
        return session.get(Sequence, JOB_SEQUENCE) is not None


def _check_schema(engine: Engine) -> None:
    """Raise AppError(OLD_SCHEMA) when an existing table's columns differ from the code,
    or when a seeded database lacks a sequence that this version needs.

    Runs before anything is created, so an old database is left exactly as it was.
    Missing tables are fine: `create_tables` adds them.
    """
    inspector = inspect(engine)
    existing = set(inspector.get_table_names())
    for table in Base.metadata.sorted_tables:
        if table.name not in existing:
            continue
        columns = {column["name"] for column in inspector.get_columns(table.name)}
        if columns != {column.name for column in table.columns}:
            raise AppError(OLD_SCHEMA)
    # A seeded database (it has sequences) must have every sequence this version uses.
    if Sequence.__tablename__ in existing:
        with Session(engine) as session:
            names = set(session.scalars(select(Sequence.name)))
        if names and not REQUIRED_SEQUENCES <= names:
            raise AppError(OLD_SCHEMA)


def _open_database(settings: Settings) -> Engine:
    """Check the schema, create the tables, and seed when not seeded yet.

    The seed writes the Job ID sequence row, so a missing row means the seed never
    finished, for example when the first start was stopped half-way.
    """
    path = settings.database_path
    is_new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = make_engine(path)
    try:
        try:
            _check_schema(engine)
        except DatabaseError as error:
            raise AppError(NOT_A_DATABASE) from error
        create_tables(engine)
        with engine.begin() as connection:  # Core's rule, lifted by FR-19
            connection.execute(text("DROP INDEX IF EXISTS one_pending_import_per_supplier"))
        if not _is_seeded(engine):
            with Session(engine) as session:
                seed(session)
    except BaseException:
        engine.dispose()
        if is_new:  # do not leave behind a file this start created
            _delete_database_files(path)
        raise
    return engine


def _delete_database_files(path: Path) -> None:
    """The database file and SQLite's journal, WAL and shared-memory files."""
    for suffix in ("", "-journal", "-wal", "-shm"):
        path.with_name(path.name + suffix).unlink(missing_ok=True)


def init_database(settings: Settings) -> sessionmaker[Session]:
    """Open the database, creating and seeding it on first start. Returns the session factory."""
    return sessionmaker(_open_database(settings), expire_on_commit=False)


def reset_database(settings: Settings) -> None:
    """Delete the database file, the generated supplier files and the uploaded files, and
    create the database again with the suppliers and the demo jobs and exports
    (`seed_demo`). Stop the app first.

    The export sequence starts again, so an old file would carry a new export's name, and
    an uploaded file would answer an export that no longer exists. If the demo data fails,
    the database and the files are deleted again and the error is raised; the next start
    then creates a database with only the suppliers.
    """
    _delete_generated(settings)
    engine = _open_database(settings)
    try:
        with Session(engine) as session:
            seed_demo(session, settings)
    except BaseException:
        engine.dispose()
        try:
            _delete_generated(settings)
        except OSError:  # the original error matters more; it is raised below
            logger.exception("Could not remove the database or files after a failed reset")
        raise
    engine.dispose()


def _delete_generated(settings: Settings) -> None:
    """The database files and every file in the export and upload folders."""
    _delete_database_files(settings.database_path)
    for folder in (settings.export_dir, settings.upload_dir):
        if folder.is_dir():
            for path in folder.iterdir():
                if path.is_file():
                    path.unlink()

"""Demo data and database setup (AD-16). Fictional suppliers only."""

from pathlib import Path

from sqlalchemy import Engine, inspect, select
from sqlalchemy.exc import DatabaseError
from sqlalchemy.orm import Session, sessionmaker

from pts.db.tables import (
    EXPORT_SEQUENCE,
    JOB_SEQUENCE,
    Base,
    Sequence,
    Supplier,
    create_tables,
    make_engine,
)
from pts.services.errors import AppError
from pts.settings import Settings

# Fixed IDs, so seeded data and later example files always agree.
SUPPLIERS = ((1, "Leverandør Alfa"), (2, "Leverandør Beta"), (3, "Leverandør Gamma"))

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
        session.add_all(Supplier(id=id, name=name) for id, name in SUPPLIERS)
        session.merge(Sequence(name=JOB_SEQUENCE, last_value=0))
        session.merge(Sequence(name=EXPORT_SEQUENCE, last_value=0))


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
    """Delete the database file and the generated supplier files, and create the database
    again with the seed. Stop the app first.

    The export sequence starts again, so an old file would carry a new export's name.
    """
    _delete_database_files(settings.database_path)
    if settings.export_dir.is_dir():
        for path in settings.export_dir.iterdir():
            if path.is_file():
                path.unlink()
    _open_database(settings).dispose()

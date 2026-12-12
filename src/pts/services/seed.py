"""Demo data and database setup (AD-16). Fictional suppliers only."""

from pathlib import Path

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from pts.db.tables import JOB_SEQUENCE, Sequence, Supplier, create_tables, make_engine
from pts.settings import Settings

# Fixed IDs, so seeded data and later example files always agree.
SUPPLIERS = ((1, "Leverandør Alfa"), (2, "Leverandør Beta"), (3, "Leverandør Gamma"))


def seed(session: Session) -> None:
    """Load the demo suppliers and set the Job ID sequence so the next job is PTS-0001.

    Runs on an empty database, in one transaction.
    """
    with session.begin():
        session.add_all(Supplier(id=id, name=name) for id, name in SUPPLIERS)
        session.merge(Sequence(name=JOB_SEQUENCE, last_value=0))


def _is_seeded(engine: Engine) -> bool:
    with Session(engine) as session:
        return session.get(Sequence, JOB_SEQUENCE) is not None


def _open_database(settings: Settings) -> Engine:
    """Create the tables, and seed when the database has not been seeded yet.

    The seed writes the Job ID sequence row, so a missing row means the seed never
    finished, for example when the first start was stopped half-way.
    """
    path = settings.database_path
    is_new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = make_engine(path)
    try:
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
    """Delete the database file and create it again with the seed. Stop the app first."""
    _delete_database_files(settings.database_path)
    _open_database(settings).dispose()

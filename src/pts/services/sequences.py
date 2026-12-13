"""Named counters for IDs that are never reused (Job ID, Export ID)."""

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from pts.db.tables import Sequence


def next_value(session: Session, name: str) -> int:
    """The next number of the counter `name`, inside the caller's transaction."""
    # The UPDATE comes first, so the write lock is held before the value is read.
    session.execute(
        update(Sequence).where(Sequence.name == name).values(last_value=Sequence.last_value + 1)
    )
    return session.scalar(select(Sequence.last_value).where(Sequence.name == name))

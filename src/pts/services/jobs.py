"""Job use cases. Each is one function and one transaction (AD-2)."""

from collections.abc import Mapping

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from pts.db.tables import JOB_SEQUENCE, Job, Sequence, Supplier
from pts.domain.jobs import format_job_id, validate_new_job
from pts.services.errors import AppError

INVALID_JOB = "invalid_job"


def _next_value(session: Session, name: str) -> int:
    # The UPDATE comes first, so the write lock is held before the value is read.
    session.execute(
        update(Sequence).where(Sequence.name == name).values(last_value=Sequence.last_value + 1)
    )
    return session.scalar(select(Sequence.last_value).where(Sequence.name == name))


def create_job(session: Session, data: Mapping[str, object], user: str) -> str:
    """Create an open job with no stage dates and Stoppet Nei (PRD FR-1). Returns the Job ID.

    Raises AppError(INVALID_JOB) with field error codes, and stores nothing, on invalid data.
    """
    with session.begin():
        supplier_ids = set(session.scalars(select(Supplier.id)))
        result = validate_new_job(data, supplier_ids)
        if not result.ok:
            raise AppError(INVALID_JOB, result.errors)
        new = result.job
        job_id = format_job_id(_next_value(session, JOB_SEQUENCE))
        session.add(
            Job(
                job_id=job_id,
                room=new.room,
                area=new.area,
                drawing_number=new.drawing_number,
                revision=new.revision,
                supplier_id=new.supplier_id,
                due_date=new.due_date,
                stopped=False,
                created_by=user,
            )
        )
    return job_id

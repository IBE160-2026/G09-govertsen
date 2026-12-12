"""Job use cases. Each is one function and one transaction (AD-2)."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from pts.db.tables import JOB_SEQUENCE, HistoryEntry, Job, Sequence, Supplier
from pts.domain.fields import FIELDS, STAGE_KEYS
from pts.domain.jobs import format_job_id, validate_new_job
from pts.domain.stages import active_stage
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


@dataclass(frozen=True)
class HistoryItem:
    seq: int
    time: datetime
    user: str
    source: str
    field: str | None
    old_value: str | None  # canonical text (AD-13)
    new_value: str | None


@dataclass(frozen=True)
class JobDetail:
    """One job as plain data. `values` is keyed by registry key; `supplier` is the name."""

    values: dict[str, object]
    active_stage: str
    last_export_date: date | None
    history: list[HistoryItem]  # newest first

    @property
    def job_id(self) -> str:
        return self.values["job_id"]


def get_job_detail(session: Session, job_id: str) -> JobDetail | None:
    """The job with its active stage and history, newest first (PRD FR-5). Reads only."""
    row = session.execute(
        select(Job, Supplier.name).join(Supplier).where(Job.job_id == job_id)
    ).first()
    if row is None:
        return None
    job, supplier_name = row
    values = {
        spec.key: supplier_name if spec.key == "supplier" else getattr(job, spec.key)
        for spec in FIELDS
    }
    entries = session.scalars(
        select(HistoryEntry).where(HistoryEntry.job_id == job_id).order_by(HistoryEntry.seq.desc())
    )
    return JobDetail(
        values=values,
        active_stage=active_stage({key: values[key] for key in STAGE_KEYS}),
        last_export_date=None,  # exports arrive in Epic 2
        history=[
            HistoryItem(e.seq, e.time, e.user, e.source, e.field, e.old_value, e.new_value)
            for e in entries
        ],
    )

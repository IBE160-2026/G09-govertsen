"""Job use cases. Each is one function and one transaction (AD-2); `change_job` is the
shared write inside the transaction of a use case."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from pts.clock import Clock
from pts.db.tables import JOB_SEQUENCE, Export, ExportRow, HistoryEntry, Job, Supplier
from pts.domain.comparison import Write
from pts.domain.fields import FIELDS, STAGE_KEYS, canonical_to_text
from pts.domain.history import CLOSE, DELIVERY, MANUAL_UPDATE, REOPEN
from pts.domain.jobs import (
    format_job_id,
    is_open,
    validate_delivery_date,
    validate_job_edit,
    validate_new_job,
)
from pts.domain.manual_update import MANUAL_FIELDS, plan_update
from pts.domain.revisions import apply_flag_decision, register_revision
from pts.domain.stages import active_stage
from pts.services.errors import AppError, UpdateRefused
from pts.services.exports import JOB_ROW_FIELD
from pts.services.sequences import next_value

# Stored job values that the flags need beside the registry fields (FR-24).
FLAG_INPUTS = ("delivered_date", "closed_by_hand", "new_revision_mark", "revision_mismatch_flag")

INVALID_JOB = "invalid_job"
UNKNOWN_JOB = "unknown_job"
JOB_CLOSED = "job_closed"
INVALID_DELIVERY = "invalid_delivery"
JOB_OPEN = "job_open"
JOB_CHANGED = "job_changed"
INVALID_REVISION = "invalid_revision"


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
        job_id = format_job_id(next_value(session, JOB_SEQUENCE))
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


def edit_job(session: Session, job_id: str, data: Mapping[str, object]) -> None:
    """Change room, area, drawing number, supplier and due date (PRD FR-2).

    Not recorded in the history (§7.2). Raises AppError(UNKNOWN_JOB), or
    AppError(INVALID_JOB) with field error codes and nothing stored.
    """
    with session.begin():
        if session.get(Job, job_id) is None:
            raise AppError(UNKNOWN_JOB)
        supplier_ids = set(session.scalars(select(Supplier.id)))
        values, errors = validate_job_edit(data, supplier_ids)
        if errors:
            raise AppError(INVALID_JOB, errors)
        values["supplier_id"] = values.pop("supplier")
        session.execute(update(Job).where(Job.job_id == job_id).values(values))


def register_delivery(session: Session, job_id: str, raw: object, clock: Clock, user: str) -> None:
    """Close an open job as delivered, with its history entry (PRD FR-29a, AD-15).

    Raises AppError(UNKNOWN_JOB), AppError(JOB_CLOSED), or AppError(INVALID_DELIVERY) with
    the error code of `delivered_date`; nothing is stored then.
    """
    with session.begin():
        row = session.execute(
            select(Job.delivered_date, Job.closed_by_hand).where(Job.job_id == job_id)
        ).first()
        if row is None:
            raise AppError(UNKNOWN_JOB)
        if not is_open(*row):
            raise AppError(JOB_CLOSED)
        delivered, error = validate_delivery_date(raw, clock.today())
        if error:
            raise AppError(INVALID_DELIVERY, {"delivered_date": error})
        # Only an open job is closed, also when two requests arrive together.
        closed = session.execute(
            update(Job)
            .where(
                Job.job_id == job_id, Job.delivered_date.is_(None), Job.closed_by_hand.is_(False)
            )
            .values(delivered_date=delivered)
        ).rowcount
        if not closed:
            raise AppError(JOB_CLOSED)
        session.add(
            HistoryEntry(
                job_id=job_id,
                source=DELIVERY,
                import_id=None,
                user=user,
                time=clock.now(),
                field="delivered_date",
                old_value=None,
                new_value=canonical_to_text(delivered),
            )
        )


def close_job(session: Session, job_id: str, clock: Clock, user: str) -> None:
    """Close an open job without a delivery, with its history entry (PRD FR-29b, AD-15).

    Raises AppError(UNKNOWN_JOB) or AppError(JOB_CLOSED); nothing is stored then.
    """
    with session.begin():
        # The UPDATE comes first, so only an open job is closed, also when requests collide.
        closed = session.execute(
            update(Job)
            .where(
                Job.job_id == job_id, Job.delivered_date.is_(None), Job.closed_by_hand.is_(False)
            )
            .values(closed_by_hand=True)
        ).rowcount
        if not closed:
            known = session.get(Job, job_id) is not None
            raise AppError(JOB_CLOSED if known else UNKNOWN_JOB)
        _record_event(session, job_id, CLOSE, "closed_by_hand", False, True, clock, user)


def reopen_job(session: Session, job_id: str, clock: Clock, user: str) -> None:
    """Make a closed job open again: the stage dates stay and the delivered date is cleared,
    with a history entry (PRD FR-29b, AD-15).

    Raises AppError(UNKNOWN_JOB) or AppError(JOB_OPEN); nothing is stored then.
    """
    with session.begin():
        session.execute(update(Job).where(Job.job_id == "").values(job_id=""))  # write lock
        row = session.execute(
            select(Job.delivered_date, Job.closed_by_hand).where(Job.job_id == job_id)
        ).first()
        if row is None:
            raise AppError(UNKNOWN_JOB)
        if is_open(*row):
            raise AppError(JOB_OPEN)
        session.execute(
            update(Job)
            .where(Job.job_id == job_id)
            .values(delivered_date=None, closed_by_hand=False)
        )
        delivered = row.delivered_date
        if delivered is not None:
            event = ("delivered_date", delivered, None)
        else:
            event = ("closed_by_hand", True, False)
        _record_event(session, job_id, REOPEN, *event, clock, user)


def _record_event(
    session: Session,
    job_id: str,
    source: str,
    field: str,
    old: object,
    new: object,
    clock: Clock,
    user: str,
) -> None:
    session.add(
        HistoryEntry(
            job_id=job_id,
            source=source,
            import_id=None,
            user=user,
            time=clock.now(),
            field=field,
            old_value=canonical_to_text(old),
            new_value=canonical_to_text(new),
        )
    )


def update_by_hand(
    session: Session,
    job_id: str,
    form: Mapping[str, str],
    seen: int,
    clock: Clock,
    user: str,
) -> int:
    """Save a manual update of an open job and return how many fields changed (PRD FR-28).

    `seen` is the job's latest history number when the form was opened: a later change is
    never overwritten. Raises AppError(UNKNOWN_JOB), AppError(JOB_CLOSED),
    AppError(JOB_CHANGED) or UpdateRefused with the broken rules; nothing is stored then.
    """
    with session.begin():
        session.execute(update(Job).where(Job.job_id == "").values(job_id=""))  # write lock
        job = session.get(Job, job_id)
        if job is None:
            raise AppError(UNKNOWN_JOB)
        if not is_open(job.delivered_date, job.closed_by_hand):
            raise AppError(JOB_CLOSED)
        if latest_change(session, job_id) != seen:
            raise AppError(JOB_CHANGED)
        current = {spec.key: getattr(job, spec.key) for spec in MANUAL_FIELDS}
        writes, problems = plan_update(form, current)
        if problems:
            raise UpdateRefused(problems)
        change_job(session, job_id, writes, MANUAL_UPDATE, None, user, clock.now())
    return len(writes)


def latest_change(session: Session, job_id: str) -> int:
    """The number of the job's latest history entry, 0 when it has none."""
    return session.scalar(
        select(func.coalesce(func.max(HistoryEntry.seq), 0)).where(HistoryEntry.job_id == job_id)
    )


def register_new_revision(session: Session, job_id: str, raw: object, user: str) -> bool:
    """Save `raw` as the current revision of the job (PRD FR-3). Returns whether it changed.

    The domain decides the new-revision mark and the mismatch flag (AD-7); the same
    revision changes nothing. Only the revision, the mark and the flag are read or
    written: no stage dates, no other field and no history entry (PRD §7.2), so `user`
    is not stored.
    A closed job gets no new revision. Raises AppError(UNKNOWN_JOB), AppError(JOB_CLOSED),
    or AppError(INVALID_REVISION) with field error codes.
    """
    with session.begin():
        session.execute(update(Job).where(Job.job_id == "").values(job_id=""))  # write lock
        row = session.execute(
            select(
                Job.revision,
                Job.new_revision_mark,
                Job.revision_mismatch_flag,
                Job.delivered_date,
                Job.closed_by_hand,
            ).where(Job.job_id == job_id)
        ).first()
        if row is None:
            raise AppError(UNKNOWN_JOB)
        current_revision, mark, mismatch_flag, delivered, closed_by_hand = row
        if not is_open(delivered, closed_by_hand):  # no supplier file would carry the mark
            raise AppError(JOB_CLOSED)
        result = register_revision(current_revision, raw)
        if not result.ok:
            raise AppError(INVALID_REVISION, {"revision": result.error})
        if not result.changed:
            return False
        session.execute(
            update(Job)
            .where(Job.job_id == job_id)
            .values(
                revision=result.revision,
                new_revision_mark=apply_flag_decision(result.mark, mark),
                revision_mismatch_flag=apply_flag_decision(result.mismatch_flag, mismatch_flag),
            )
        )
    return True


def change_job(
    session: Session,
    job_id: str,
    writes: Sequence[Write],
    source: str,
    import_id: int | None,
    user: str,
    time: datetime,
) -> None:
    """The one write of supplier-reported values: the job and one history entry per field,
    inside the caller's transaction (AD-2, AD-15)."""
    if not writes:
        return
    session.execute(
        update(Job).where(Job.job_id == job_id).values({write.field: write.new for write in writes})
    )
    session.add_all(
        HistoryEntry(
            job_id=job_id,
            source=source,
            import_id=import_id,
            user=user,
            time=time,
            field=write.field,
            old_value=canonical_to_text(write.old),
            new_value=canonical_to_text(write.new),
        )
        for write in writes
    )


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
    flag_inputs: dict[str, object]  # `FLAG_INPUTS`, beside the registry values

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
    # The latest export that holds the job, by the global export sequence: a job that
    # moved to another supplier counts its exports under both.
    last_export_date = session.scalar(
        select(Export.export_date)
        .join(ExportRow)
        .where(ExportRow.job_id == job_id, ExportRow.field == JOB_ROW_FIELD)
        .order_by(Export.sequence_number.desc())
        .limit(1)
    )
    entries = session.scalars(
        select(HistoryEntry).where(HistoryEntry.job_id == job_id).order_by(HistoryEntry.seq.desc())
    )
    return JobDetail(
        flag_inputs={key: getattr(job, key) for key in FLAG_INPUTS},
        values=values,
        active_stage=active_stage({key: values[key] for key in STAGE_KEYS}),
        last_export_date=last_export_date,
        history=[
            HistoryItem(e.seq, e.time, e.user, e.source, e.field, e.old_value, e.new_value)
            for e in entries
        ],
    )


def list_jobs(session: Session) -> list[dict[str, object]]:
    """Every job as registry values (the supplier as its name), with `active_stage` and
    `last_export_date`, read in bulk (PRD FR-23). Reads only."""
    with session.begin():
        rows = session.execute(select(Job, Supplier.name).join(Supplier)).all()
        # In export order, so the latest export of each job is written last.
        exported = dict(
            session.execute(
                select(ExportRow.job_id, Export.export_date)
                .join(Export)
                .where(ExportRow.field == JOB_ROW_FIELD)
                .order_by(Export.sequence_number)
            ).all()
        )
        jobs = []
        for job, supplier_name in rows:
            values = {
                spec.key: supplier_name if spec.key == "supplier" else getattr(job, spec.key)
                for spec in FIELDS
            }
            values |= {key: getattr(job, key) for key in FLAG_INPUTS}
            values["active_stage"] = active_stage({key: values[key] for key in STAGE_KEYS})
            values["last_export_date"] = exported.get(job.job_id)
            jobs.append(values)
    return jobs

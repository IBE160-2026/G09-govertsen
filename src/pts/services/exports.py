"""Supplier file use case and reads (PRD FR-6, FR-8; AD-2, AD-5)."""

import logging
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from pts.clock import Clock
from pts.db.tables import EXPORT_SEQUENCE, Export, ExportRow, HistoryEntry, Job, Supplier
from pts.domain.exports import export_row, export_sort_key, format_export_id
from pts.domain.fields import FIELDS, canonical_to_text
from pts.domain.jobs import is_open
from pts.domain.revisions import (
    RevisionEvent,
    apply_flag_decision,
    mismatch_flag_decision,
    new_revision_mark_decision,
)
from pts.excel.supplier_file import supplier_file
from pts.services.errors import AppError
from pts.services.sequences import next_value
from pts.settings import Settings

logger = logging.getLogger("pts")

# The export row field that holds the Job ID: one per job in the export.
JOB_ROW_FIELD = "job_id"

UNKNOWN_SUPPLIER = "unknown_supplier"
NO_OPEN_JOBS = "no_open_jobs"
# Building, saving or committing failed; nothing was stored and no file is left.
EXPORT_FAILED = "export_failed"


@dataclass(frozen=True)
class GeneratedExport:
    export_id: str
    supplier_name: str
    job_count: int


def generate_supplier_file(
    session: Session, supplier_id: int, settings: Settings, clock: Clock, user: str
) -> GeneratedExport:
    """Build the supplier's file of open jobs, save it and store the export (FR-6, AD-5).

    One transaction allocates the Export ID, reads the jobs, writes the file to a
    temporary name in the export folder and renames it, then stores the export and its
    rows from the same in-memory values, clears the new-revision mark of every job in the
    file (FR-10) and commits. On any failure the files this call
    wrote are removed and nothing is stored or cleared. A file that already has the export's name is
    never overwritten: the export fails. Raises AppError(UNKNOWN_SUPPLIER),
    AppError(NO_OPEN_JOBS), or AppError(EXPORT_FAILED) with the cause chained.
    """
    export_dir = settings.export_dir
    temporary: Path | None = None
    saved: Path | None = None
    try:
        with session.begin():
            supplier_name = session.scalar(select(Supplier.name).where(Supplier.id == supplier_id))
            if supplier_name is None:
                raise AppError(UNKNOWN_SUPPLIER)
            # Allocated first: the UPDATE takes the write lock before the jobs are read.
            sequence_number = next_value(session, EXPORT_SEQUENCE)
            jobs = [
                job
                for job in session.scalars(select(Job).where(Job.supplier_id == supplier_id))
                if is_open(job.delivered_date, job.closed_by_hand)
            ]
            if not jobs:
                raise AppError(NO_OPEN_JOBS)
            jobs.sort(key=lambda job: export_sort_key(job.room, job.drawing_number, job.job_id))

            export_date = clock.today()
            export_id = format_export_id(export_date, sequence_number)
            rows = [
                export_row(
                    job_values(job, supplier_name),
                    export_id,
                    export_date,
                    new_revision=job.new_revision_mark,
                )
                for job in jobs
            ]
            content = supplier_file(rows)

            file_name = f"{export_id}.xlsx"
            export_dir.mkdir(parents=True, exist_ok=True)
            target = export_dir / file_name
            if target.exists():
                raise FileExistsError(f"{target} exists; it belongs to no export of this database")
            temporary = export_dir / f".{file_name}.tmp"
            temporary.write_bytes(content)
            os.replace(temporary, target)
            temporary, saved = None, target

            last_number = session.scalar(
                select(func.max(Export.number)).where(Export.supplier_id == supplier_id)
            )
            session.add(
                Export(
                    export_id=export_id,
                    supplier_id=supplier_id,
                    number=(last_number or 0) + 1,
                    sequence_number=sequence_number,
                    export_date=export_date,
                    created_at=clock.now(),
                    user=user,
                    last_history_seq=session.scalar(select(func.max(HistoryEntry.seq))) or 0,
                    file_name=file_name,
                )
            )
            session.flush()  # the export row exists before its cells refer to it
            session.add_all(
                ExportRow(
                    export_id=export_id,
                    job_id=row[JOB_ROW_FIELD],
                    field=key,
                    value=canonical_to_text(value),
                )
                for row in rows
                for key, value in row.items()
            )
            _mark_exported(jobs)
    except BaseException as error:
        for path in (temporary, saved):
            if path is not None:
                try:
                    path.unlink(missing_ok=True)
                except OSError:  # the original error matters more; it is raised below
                    logger.exception("Could not remove %s after a failed export", path)
        if isinstance(error, AppError) or not isinstance(error, Exception):
            raise
        raise AppError(EXPORT_FAILED) from error
    return GeneratedExport(export_id, supplier_name, len(rows))


def _mark_exported(jobs: list[Job]) -> None:
    """The jobs are in the file: the domain decides their marks (FR-10, AD-7). No history."""
    mark = new_revision_mark_decision(RevisionEvent.EXPORTED)
    mismatch_flag = mismatch_flag_decision(RevisionEvent.EXPORTED)
    for job in jobs:
        job.new_revision_mark = apply_flag_decision(mark, job.new_revision_mark)
        job.revision_mismatch_flag = apply_flag_decision(mismatch_flag, job.revision_mismatch_flag)


def job_values(job: Job, supplier_name: str) -> dict[str, object]:
    """The job's canonical values keyed by registry key; the supplier as its name."""
    return {
        spec.key: supplier_name if spec.key == "supplier" else getattr(job, spec.key)
        for spec in FIELDS
    }


@dataclass(frozen=True)
class SupplierSummary:
    id: int
    name: str
    last_export_date: date | None  # «Sist sendt»: the date of the latest export


def list_suppliers_with_last_export(session: Session) -> list[SupplierSummary]:
    """Every supplier by name, with the date of its latest export (highest number). Reads only."""
    latest = (
        select(Export.supplier_id, func.max(Export.number).label("number"))
        .group_by(Export.supplier_id)
        .subquery()
    )
    rows = session.execute(
        select(Supplier.id, Supplier.name, Export.export_date)
        .outerjoin(latest, latest.c.supplier_id == Supplier.id)
        .outerjoin(
            Export,
            (Export.supplier_id == latest.c.supplier_id) & (Export.number == latest.c.number),
        )
    )
    suppliers = [SupplierSummary(id, name, export_date) for id, name, export_date in rows]
    return sorted(suppliers, key=lambda s: (s.name.casefold(), s.name))


@dataclass(frozen=True)
class ExportSummary:
    export_id: str
    supplier_name: str
    export_date: date
    job_count: int
    file_name: str
    file_available: bool  # the saved file is still in the export folder


def get_export(session: Session, settings: Settings, export_id: str) -> ExportSummary | None:
    """The confirmation data of a stored export, or None. Reads only."""
    row = session.execute(
        select(Export.export_date, Supplier.name, Export.file_name)
        .join(Supplier)
        .where(Export.export_id == export_id)
    ).first()
    if row is None:
        return None
    export_date, name, file_name = row
    job_count = session.scalar(
        select(func.count())
        .select_from(ExportRow)
        .where(ExportRow.export_id == export_id, ExportRow.field == JOB_ROW_FIELD)
    )
    available = (settings.export_dir / file_name).is_file()
    return ExportSummary(export_id, name, export_date, job_count, file_name, available)


def export_file_path(session: Session, settings: Settings, export_id: str) -> Path | None:
    """The saved file of a stored export, or None when there is no such export or file."""
    file_name = session.scalar(select(Export.file_name).where(Export.export_id == export_id))
    if file_name is None:
        return None
    path = settings.export_dir / file_name
    return path if path.is_file() else None

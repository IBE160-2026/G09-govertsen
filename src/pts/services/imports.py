"""Receive a returned supplier file and keep it as a pending import (PRD FR-11, FR-12;
AD-1, AD-2, AD-3, AD-10).

An upload runs the file checks F1 to F5 and the one-pending-import rule. A file that
passes them becomes a pending import: the file in the upload folder and its typed raw
cells in the database, stored in one transaction (AD-2). Job data and exports are only
read. `evaluate_pending_import` compares an import's rows with its export and the current
jobs (Story 3.3), and `get_change_view` turns that into the change view (Story 3.4); both
only read. `approve_import` applies a pending import and `reject_import` rejects it.
"""

import json
import logging
import os
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import distinct, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from pts.clock import Clock
from pts.db.tables import (
    APPROVED,
    PENDING,
    REJECTED,
    ConflictChoice,
    Export,
    ExportRow,
    HistoryEntry,
    ImportCell,
    ImportLog,
    Job,
    PendingImport,
    Supplier,
)
from pts.domain.approval import fingerprint, snapshot
from pts.domain.cells import raw_from_text, raw_to_text
from pts.domain.change_view import ChangeView, build_change_view
from pts.domain.comparison import (
    Cause,
    Choice,
    ImportEvaluation,
    evaluate_import,
    row_job_id,
)
from pts.domain.exports import export_row
from pts.domain.fields import FILE_FIELDS, canonical_from_text
from pts.domain.file_checks import F3, UNKNOWN_EXPORT_ID, FileProblem, check_export
from pts.domain.history import IMPORT, MANUAL_UPDATE
from pts.domain.jobs import is_open
from pts.domain.revisions import apply_flag_decision, approved_row_flag_decision
from pts.excel.reader import FileRow, read_supplier_file
from pts.services.errors import AppError, FileRejected, SupplierHasPendingImport
from pts.services.exports import job_values
from pts.services.jobs import change_job
from pts.settings import Settings

logger = logging.getLogger("pts")

# The accepted file could not be stored; neither the import nor its file is left behind.
UPLOAD_FAILED = "upload_failed"
# No import has the id.
UNKNOWN_IMPORT = "unknown_import"
# The import is already approved or rejected (FR-18).
IMPORT_DECIDED = "import_decided"
# What the planner was shown is no longer what approval would do (AD-4).
IMPORT_CHANGED = "import_changed"

STORED_SUFFIX = ".xlsx"

# The largest id SQLite can hold; a larger one names no import.
MAX_ID = 2**63 - 1


@dataclass(frozen=True)
class AcceptedUpload:
    import_id: int
    file_name: str  # the name the planner uploaded, shown only
    export_id: str
    supplier_name: str
    row_count: int  # job rows in the file
    stored_name: str  # the generated name in `Settings.upload_dir`


def receive_upload(
    session: Session, settings: Settings, clock: Clock, file_name: str, data: bytes, user: str
) -> AcceptedUpload:
    """Check the file and store it as a pending import (FR-11, FR-12).

    The reader runs F1, F2, F4 and a missing or differing Export ID. Then one transaction
    finds an unknown Export ID (F3), runs F5 (`check_export`) and refuses the upload when
    the supplier already has a pending import, in that order. A rejected file raises
    FileRejected with every problem; a refused one raises SupplierHasPendingImport. Neither
    is written.

    An accepted file is written to a generated name in the upload folder, never to the
    uploaded name, before the import and one row per raw cell are committed. If the commit
    fails, the file is removed again. Two uploads for one supplier that commit at the same
    time meet the database's one-pending index: the later one gets the same refusal.
    Raises AppError(UPLOAD_FAILED), with the cause chained, when the file or the import
    cannot be stored. Job data and exports are only read.
    """
    content = read_supplier_file(file_name, data)
    if isinstance(content, list):
        raise FileRejected(content)
    export_id = content.export_id
    supplier_id: int | None = None
    supplier_name = ""
    stored_name: str | None = None
    try:
        with session.begin():
            found = session.execute(
                select(Export.supplier_id, Supplier.name)
                .join(Supplier, Export.supplier_id == Supplier.id)
                .where(Export.export_id == export_id)
            ).one_or_none()
            if found is None:
                raise FileRejected([FileProblem(F3, UNKNOWN_EXPORT_ID, {"export_id": export_id})])
            supplier_id, supplier_name = found
            problems = check_export(
                export_id,
                _latest_export_id(session, supplier_id),
                supplier_name,
                _has_approved_import(session, export_id),
            )
            if problems:
                raise FileRejected(problems)
            pending_id = _pending_import_id(session, supplier_id)
            if pending_id is not None:
                raise SupplierHasPendingImport(supplier_name, pending_id)

            stored_name = _save(settings.upload_dir, clock, data)
            pending = PendingImport(
                export_id=export_id,
                supplier_id=supplier_id,
                state=PENDING,
                file_name=file_name,
                stored_name=stored_name,
                uploaded_at=clock.now(),
                user=user,
            )
            session.add(pending)
            session.flush()  # the import exists before its cells refer to it
            session.add_all(
                ImportCell(
                    import_id=pending.id,
                    row_number=row.row_number,
                    field=key,
                    kind=cell.kind.value,
                    value=raw_to_text(cell),
                )
                for row in content.rows
                for key, cell in row.cells.items()
            )
            import_id = pending.id
    except BaseException as error:
        if stored_name is not None:
            _remove(settings.upload_dir / stored_name)
        if isinstance(error, AppError) or not isinstance(error, Exception):
            raise
        if _breaks_one_pending_rule(error) and supplier_id is not None:
            # Another upload for the supplier committed first (the one-pending index).
            pending_id = _pending_after_conflict(session, supplier_id)
            if pending_id is not None:
                raise SupplierHasPendingImport(supplier_name, pending_id) from None
        raise AppError(UPLOAD_FAILED) from error
    return AcceptedUpload(
        import_id, file_name, export_id, supplier_name, len(content.rows), stored_name
    )


def _breaks_one_pending_rule(error: BaseException) -> bool:
    """The error is the one-pending index refusing a second pending import of a supplier.

    SQLite names a unique index by its columns: «UNIQUE constraint failed:
    pending_import.supplier_id». Any other integrity error is a fault, not a refusal.
    """
    return isinstance(error, IntegrityError) and "pending_import.supplier_id" in str(error.orig)


def _latest_export_id(session: Session, supplier_id: int) -> str:
    """The supplier's export with the highest number (AD-5), never the latest date."""
    return session.scalar(
        select(Export.export_id)
        .where(Export.supplier_id == supplier_id)
        .order_by(Export.number.desc())
        .limit(1)
    )


def _has_approved_import(session: Session, export_id: str) -> bool:
    return (
        session.scalar(
            select(PendingImport.id)
            .where(PendingImport.export_id == export_id, PendingImport.state == APPROVED)
            .limit(1)
        )
        is not None
    )


def _pending_import_id(session: Session, supplier_id: int) -> int | None:
    """The supplier's pending import, or None. In Core there is at most one."""
    return session.scalar(
        select(PendingImport.id).where(
            PendingImport.supplier_id == supplier_id, PendingImport.state == PENDING
        )
    )


def _pending_after_conflict(session: Session, supplier_id: int) -> int | None:
    """The pending import that won a race, read in a new transaction; None if unreadable."""
    try:
        with session.begin():
            return _pending_import_id(session, supplier_id)
    except Exception:  # the original error is raised as UPLOAD_FAILED instead
        logger.exception("Could not read the pending import after a conflict")
        return None


def _save(upload_dir: Path, clock: Clock, data: bytes) -> str:
    """Write `data` under a new generated name in `upload_dir` and return that name."""
    stored_name = f"{clock.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex}{STORED_SUFFIX}"
    temporary = upload_dir / f".{stored_name}.tmp"
    target = upload_dir / stored_name
    try:
        upload_dir.mkdir(parents=True, exist_ok=True)
        with open(temporary, "xb") as file:  # never overwrites
            file.write(data)
        if target.exists():
            raise FileExistsError(f"{target} exists")
        os.replace(temporary, target)
    except Exception as error:
        _remove(temporary)
        raise AppError(UPLOAD_FAILED) from error
    return stored_name


def _remove(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError:  # the original error matters more; it is raised by the caller
        logger.exception("Could not remove %s after a failed upload", path)


@dataclass(frozen=True)
class PendingImportSummary:
    id: int
    supplier_name: str
    export_id: str
    file_name: str
    uploaded_at: datetime
    row_count: int  # job rows in the file


def list_pending_imports(session: Session) -> list[PendingImportSummary]:
    """Every pending import, oldest upload first. Reads only."""
    rows = session.execute(
        select(
            PendingImport.id,
            Supplier.name,
            PendingImport.export_id,
            PendingImport.file_name,
            PendingImport.uploaded_at,
            func.count(distinct(ImportCell.row_number)),
        )
        .join(Supplier, PendingImport.supplier_id == Supplier.id)
        .outerjoin(ImportCell, ImportCell.import_id == PendingImport.id)
        .where(PendingImport.state == PENDING)
        .group_by(PendingImport.id)
        .order_by(PendingImport.uploaded_at, PendingImport.id)
    )
    return [PendingImportSummary(*row) for row in rows]


def get_import_rows(session: Session, import_id: int) -> tuple[FileRow, ...]:
    """The stored job rows of an import, as the reader gave them (AD-3). Reads only.

    Rows are in Excel row order and cells in file column order; empty for an unknown id.
    """
    order = {spec.key: index for index, spec in enumerate(FILE_FIELDS)}
    cells: dict[int, dict] = {}
    for row_number, field, kind, value in session.execute(
        select(ImportCell.row_number, ImportCell.field, ImportCell.kind, ImportCell.value)
        .where(ImportCell.import_id == import_id)
        .order_by(ImportCell.row_number)
    ):
        cells.setdefault(row_number, {})[field] = raw_from_text(kind, value)
    return tuple(
        FileRow(row_number, dict(sorted(row.items(), key=lambda item: order.get(item[0], 0))))
        for row_number, row in cells.items()
    )


def evaluate_pending_import(
    session: Session, import_id: int, today: date | None = None
) -> ImportEvaluation:
    """Compare an import's rows with its export (E) and the current jobs (D) (FR-15a, AD-3).

    Loads the import, its raw cells, its export's rows and the jobs its rows name, each in
    one query, and returns the domain's evaluation. Nothing is stored: the result is
    computed again on every call. Reads only (AD-2, FR-17). Raises AppError(UNKNOWN_IMPORT)
    when no import has `import_id`.
    """
    found = session.execute(
        select(PendingImport.export_id, Supplier.name, Export.export_date)
        .join(Supplier, PendingImport.supplier_id == Supplier.id)
        .join(Export, PendingImport.export_id == Export.export_id)
        .where(PendingImport.id == import_id)
    ).one_or_none()
    if found is None:
        raise AppError(UNKNOWN_IMPORT)
    export_id, supplier_name, export_date = found
    rows = get_import_rows(session, import_id)
    exported = _export_values(session, export_id)
    # The jobs of the export too: one without a row gives W13.
    job_ids = ({row_job_id(row) for row in rows} - {None}) | set(exported)
    return evaluate_import(
        rows,
        exported,
        _current_values(session, job_ids, export_id, export_date),
        supplier_name,
        _closed_jobs(session, job_ids),
        today,
        _latest_changes(session, job_ids),
        _choices(session, import_id),
    )


def _choices(session: Session, import_id: int) -> dict[tuple[int, str], Choice]:
    stored = session.scalars(select(ConflictChoice).where(ConflictChoice.import_id == import_id))
    return {(c.row_number, c.key): Choice(c.use_file, c.seen) for c in stored}


def save_choices(
    session: Session,
    import_id: int,
    choices: Mapping[tuple[int, str], Choice],
    clock: Clock,
) -> int:
    """Store the planner's conflict choices of a pending import (FR-15b) and return how many
    were not stored because the PTS values are no longer the ones they were made on.

    Raises AppError(UNKNOWN_IMPORT) or AppError(IMPORT_DECIDED).
    """
    with session.begin():
        _claim_pending(session, import_id)
        evaluation = evaluate_pending_import(session, import_id, clock.today())
        seen = {
            (row.row_number, conflict.key): conflict.seen
            for row in evaluation.rows
            for conflict in row.conflicts
        }
        stale = 0
        for (row_number, key), choice in choices.items():
            if seen.get((row_number, key)) != choice.seen:
                stale += 1
                continue
            session.merge(
                ConflictChoice(
                    import_id=import_id,
                    row_number=row_number,
                    key=key,
                    use_file=choice.use_file,
                    seen=choice.seen,
                )
            )
    return stale


def _latest_changes(session: Session, job_ids: set[str]) -> dict[tuple[str, str], Cause]:
    """The latest import or manual update of each field of the jobs (FR-14b)."""
    entries = session.execute(
        select(
            HistoryEntry.job_id,
            HistoryEntry.field,
            HistoryEntry.source,
            HistoryEntry.time,
            HistoryEntry.user,
            HistoryEntry.seq,
        )
        .where(
            HistoryEntry.job_id.in_(job_ids),
            HistoryEntry.source.in_((IMPORT, MANUAL_UPDATE)),
        )
        .order_by(HistoryEntry.seq)
    )
    return {
        (job_id, field): Cause(source == MANUAL_UPDATE, time.date(), user, seq)
        for job_id, field, source, time, user, seq in entries
    }


@dataclass(frozen=True)
class ImportChangeView:
    """A pending import's header and its change view (FR-15a)."""

    import_id: int
    file_name: str
    supplier_name: str
    export_id: str
    uploaded_at: datetime
    row_count: int  # job rows in the file
    view: ChangeView
    fingerprint: str  # sent back on approval (AD-4)
    problems: tuple[FileProblem, ...]  # F5: why the import cannot be approved
    has_conflicts: bool = False  # a conflict field stops approval until it is decided


def get_change_view(
    session: Session, import_id: int, today: date | None = None
) -> ImportChangeView:
    """The change view of a pending import, computed live on every call (AD-3).

    The header names the file, supplier, Export ID and upload time; the view comes from
    `evaluate_pending_import`, so a job changed in PTS after the upload shows its current
    value. Reads only (AD-2, FR-17). Raises AppError(UNKNOWN_IMPORT) when no pending import
    has `import_id`: a decided import is shown from its log snapshot (Epic 4), never live.
    """
    if not 0 < import_id <= MAX_ID:
        raise AppError(UNKNOWN_IMPORT)
    with session.begin():  # one read transaction: the header and the rows agree
        found = session.execute(
            select(
                PendingImport.file_name,
                Supplier.name,
                PendingImport.export_id,
                PendingImport.uploaded_at,
            )
            .join(Supplier, PendingImport.supplier_id == Supplier.id)
            .where(PendingImport.id == import_id, PendingImport.state == PENDING)
        ).one_or_none()
        if found is None:
            raise AppError(UNKNOWN_IMPORT)
        evaluation = evaluate_pending_import(session, import_id, today)
        file_name, supplier_name, export_id, uploaded_at = found
        supplier_id = session.get(PendingImport, import_id).supplier_id
        problems = check_export(
            export_id,
            _latest_export_id(session, supplier_id),
            supplier_name,
            _has_approved_import(session, export_id),
        )
    return ImportChangeView(
        import_id=import_id,
        file_name=file_name,
        supplier_name=supplier_name,
        export_id=export_id,
        uploaded_at=uploaded_at,
        row_count=len(evaluation.rows),
        view=build_change_view(evaluation),
        fingerprint=fingerprint(evaluation),
        problems=tuple(problems),
        has_conflicts=evaluation.has_conflicts,
    )


@dataclass(frozen=True)
class Decision:
    """The stored outcome of a decided import, from its log entry."""

    import_id: int
    result: str  # APPROVED or REJECTED
    file_name: str
    supplier_name: str
    decided_at: datetime
    changed_count: int
    rejected_count: int


def get_decision(session: Session, import_id: int) -> Decision | None:
    """The decision of the import, or None when it has no log entry. Reads only."""
    if not 0 < import_id <= MAX_ID:
        return None
    entry = session.get(ImportLog, import_id)
    if entry is None:
        return None
    return Decision(
        import_id,
        entry.result,
        entry.file_name,
        entry.supplier_name,
        entry.decided_at,
        entry.changed_count,
        entry.rejected_count,
    )


IMPORT_HAS_CONFLICTS = "import_has_conflicts"


def approve_import(
    session: Session, import_id: int, seen_fingerprint: str, clock: Clock, user: str
) -> None:
    """Apply a pending import in one transaction, or nothing at all (FR-18, AD-4).

    In order: the import is still pending, it is evaluated again, F5 is checked, the
    result must match `seen_fingerprint` (what the planner was shown), the snapshot is
    built, then the write list, the mismatch flags, the history, the log entry and the
    state are written. Raises AppError(UNKNOWN_IMPORT), AppError(IMPORT_DECIDED),
    FileRejected (F5) or AppError(IMPORT_CHANGED); any other error also rolls back.
    """
    with session.begin():
        pending, supplier_name = _claim_pending(session, import_id)
        evaluation = evaluate_pending_import(session, import_id, clock.today())
        problems = check_export(
            pending.export_id,
            _latest_export_id(session, pending.supplier_id),
            supplier_name,
            _has_approved_import(session, pending.export_id),
        )
        if problems:
            raise FileRejected(problems)
        if fingerprint(evaluation) != seen_fingerprint:
            raise AppError(IMPORT_CHANGED)
        if evaluation.has_conflicts:
            raise AppError(IMPORT_HAS_CONFLICTS)

        matched = [row for row in evaluation.rows if row.matched]
        jobs = {
            job.job_id: job
            for job in session.scalars(
                select(Job).where(Job.job_id.in_({row.job_id for row in matched}))
            )
        }
        now = clock.now()
        # The log is written first, so its snapshot shows the jobs as they were decided on.
        _log_decision(session, pending, supplier_name, evaluation, APPROVED, user, now)
        for row in matched:
            job = jobs[row.job_id]
            decision = approved_row_flag_decision(
                job.revision, row.reported_revision, row.rejected, row.closed
            )
            job.revision_mismatch_flag = apply_flag_decision(decision, job.revision_mismatch_flag)
            change_job(session, row.job_id, row.writes, IMPORT, import_id, user, now)
        pending.state = APPROVED


def reject_import(session: Session, import_id: int, clock: Clock, user: str) -> None:
    """Reject a pending import in one transaction; no job changes (FR-18, AD-4).

    No F5 and no fingerprint check, so an import from an older export can be rejected.
    Raises AppError(UNKNOWN_IMPORT) or AppError(IMPORT_DECIDED).
    """
    with session.begin():
        pending, supplier_name = _claim_pending(session, import_id)
        evaluation = evaluate_pending_import(session, import_id, clock.today())
        _log_decision(session, pending, supplier_name, evaluation, REJECTED, user, clock.now())
        pending.state = REJECTED


def _claim_pending(session: Session, import_id: int) -> tuple[PendingImport, str]:
    """The pending import and its supplier's name, with the write lock held."""
    if not 0 < import_id <= MAX_ID:
        raise AppError(UNKNOWN_IMPORT)
    # The UPDATE comes first, so the write lock is held before anything is read and a
    # second decision waits, then finds the import decided.
    claimed = session.execute(
        update(PendingImport)
        .where(PendingImport.id == import_id, PendingImport.state == PENDING)
        .values(state=PENDING)
    ).rowcount
    if not claimed:
        known = session.get(PendingImport, import_id) is not None
        raise AppError(IMPORT_DECIDED if known else UNKNOWN_IMPORT)
    pending = session.get(PendingImport, import_id)
    supplier_name = session.get(Supplier, pending.supplier_id).name
    return pending, supplier_name


def _log_decision(
    session: Session,
    pending: PendingImport,
    supplier_name: str,
    evaluation: ImportEvaluation,
    result: str,
    user: str,
    time: datetime,
) -> None:
    """The one log entry of a decision, with its self-contained snapshot (FR-21, AD-3)."""
    view = build_change_view(evaluation)
    # Every row that names an existing job is labelled, also a rejected one.
    labels = {
        job_id: {"drawing_number": drawing_number, "revision": revision}
        for job_id, drawing_number, revision in session.execute(
            select(Job.job_id, Job.drawing_number, Job.revision).where(
                Job.job_id.in_({row.job_id for row in evaluation.rows} - {None})
            )
        )
    }
    counts = {
        "changed": view.changed_count,
        "unchanged": view.unchanged_count,
        "rejected": view.rejected_count,
        "warnings": view.warning_count,
    }
    session.add(
        ImportLog(
            import_id=pending.id,
            decided_at=time,
            user=user,
            result=result,
            file_name=pending.file_name,
            export_id=pending.export_id,
            supplier_name=supplier_name,
            uploaded_at=pending.uploaded_at,
            changed_count=view.changed_count if result == APPROVED else 0,
            rejected_count=view.rejected_count,
            warning_count=view.warning_count,
            snapshot=json.dumps(snapshot(evaluation, labels, counts), ensure_ascii=False),
        )
    )


_FILE_TYPES = {spec.key: spec.type for spec in FILE_FIELDS}


def _export_values(session: Session, export_id: str) -> dict[str, dict[str, object]]:
    """The export's canonical values (E) per Job ID, keyed by registry key."""
    values: dict[str, dict[str, object]] = {}
    for job_id, field, value in session.execute(
        select(ExportRow.job_id, ExportRow.field, ExportRow.value).where(
            ExportRow.export_id == export_id
        )
    ):
        if field in _FILE_TYPES:
            values.setdefault(job_id, {})[field] = canonical_from_text(_FILE_TYPES[field], value)
    return values


def _closed_jobs(session: Session, job_ids: set[str]) -> set[str]:
    """The Job IDs among `job_ids` whose job is closed."""
    if not job_ids:
        return set()
    found = session.execute(
        select(Job.job_id, Job.delivered_date, Job.closed_by_hand).where(Job.job_id.in_(job_ids))
    )
    return {job_id for job_id, delivered, closed in found if not is_open(delivered, closed)}


def _current_values(
    session: Session, job_ids: set[str], export_id: str, export_date: date
) -> dict[str, dict[str, object]]:
    """The current canonical values (D) of the jobs named, as the export maps a job (FR-8)."""
    if not job_ids:
        return {}
    return {
        job.job_id: export_row(
            job_values(job, name), export_id, export_date, new_revision=job.new_revision_mark
        )
        for job, name in session.execute(
            select(Job, Supplier.name)
            .join(Supplier, Job.supplier_id == Supplier.id)
            .where(Job.job_id.in_(job_ids))
        )
    }

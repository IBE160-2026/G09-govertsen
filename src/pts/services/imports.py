"""Receive a returned supplier file and keep it as a pending import (PRD FR-11, FR-12;
AD-1, AD-2, AD-3, AD-10).

An upload runs the file checks F1 to F5 and the one-pending-import rule. A file that
passes them becomes a pending import: the file in the upload folder and its typed raw
cells in the database, stored in one transaction (AD-2). Job data and exports are only
read. `evaluate_pending_import` compares an import's rows with its export and the current
jobs (Story 3.3), and `get_change_view` turns that into the change view (Story 3.4); both
only read. Approving and rejecting come with Epic 4.
"""

import logging
import os
import uuid
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import distinct, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from pts.clock import Clock
from pts.db.tables import (
    APPROVED,
    PENDING,
    Export,
    ExportRow,
    ImportCell,
    Job,
    PendingImport,
    Supplier,
)
from pts.domain.cells import raw_from_text, raw_to_text
from pts.domain.change_view import ChangeView, build_change_view
from pts.domain.comparison import ImportEvaluation, evaluate_import, row_job_id
from pts.domain.exports import export_row
from pts.domain.fields import FILE_FIELDS, canonical_from_text
from pts.domain.file_checks import F3, UNKNOWN_EXPORT_ID, FileProblem, check_export
from pts.excel.reader import FileRow, read_supplier_file
from pts.services.errors import AppError, FileRejected, SupplierHasPendingImport
from pts.services.exports import job_values
from pts.settings import Settings

logger = logging.getLogger("pts")

# The accepted file could not be stored; neither the import nor its file is left behind.
UPLOAD_FAILED = "upload_failed"
# No import has the id.
UNKNOWN_IMPORT = "unknown_import"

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


def evaluate_pending_import(session: Session, import_id: int) -> ImportEvaluation:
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
    return evaluate_import(
        rows,
        _export_values(session, export_id),
        _current_values(
            session, {row_job_id(row) for row in rows} - {None}, export_id, export_date
        ),
        supplier_name,
    )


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


def get_change_view(session: Session, import_id: int) -> ImportChangeView:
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
        evaluation = evaluate_pending_import(session, import_id)
    file_name, supplier_name, export_id, uploaded_at = found
    return ImportChangeView(
        import_id=import_id,
        file_name=file_name,
        supplier_name=supplier_name,
        export_id=export_id,
        uploaded_at=uploaded_at,
        row_count=len(evaluation.rows),
        view=build_change_view(evaluation),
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

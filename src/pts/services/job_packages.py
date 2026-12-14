"""The job package use cases (PRD FR-31). The preview only reads; the confirmation creates
every row in one transaction. Nothing is kept in between: the preview page carries the rows,
as text that is checked again here.
"""

import json
from collections import Counter
from dataclasses import dataclass

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from pts.db.tables import JOB_SEQUENCE, Job, Supplier
from pts.domain.file_checks import MAX_JOB_ROWS
from pts.domain.job_package import PackageRow, drawing_key, plan_package
from pts.domain.jobs import format_job_id, validate_new_job
from pts.excel.package_reader import read_job_package
from pts.services.errors import AppError, FileRejected
from pts.services.sequences import next_value

UNKNOWN_PACKAGE_SUPPLIER = "unknown_package_supplier"
INVALID_PACKAGE = "invalid_package"  # the carried rows are not what a preview sends
PACKAGE_CHANGED = "package_changed"  # PTS has changed since the preview

_ROW_KEYS = ("room", "area", "drawing_number", "revision", "due_date")


@dataclass(frozen=True)
class PackagePreview:
    supplier_id: int
    supplier_name: str
    rows: tuple[PackageRow, ...]

    @property
    def confirmation(self) -> str:
        """What the preview page sends back to create the jobs."""
        rows = [
            [
                row.job.room,
                row.job.area,
                row.job.drawing_number,
                row.job.revision,
                row.job.due_date.isoformat(),
                row.existing,
            ]
            for row in self.rows
            if row.job is not None
        ]
        skipped = len(self.rows) - len(rows)
        data = {"supplier": self.supplier_id, "skipped": skipped, "rows": rows}
        return json.dumps(data, ensure_ascii=False)


def preview_package(
    session: Session, supplier_id: int, file_name: str, data: bytes
) -> PackagePreview:
    """What the file would create for the supplier. Stores nothing.

    Raises FileRejected for a file that cannot be read as a job package, and
    AppError(UNKNOWN_PACKAGE_SUPPLIER).
    """
    supplier = session.get(Supplier, supplier_id) if 0 < supplier_id < 2**63 else None
    if supplier is None:
        raise AppError(UNKNOWN_PACKAGE_SUPPLIER)
    content = read_job_package(file_name, data)
    if content and not hasattr(content[0], "row_number"):
        raise FileRejected(content)
    numbers = session.scalars(select(Job.drawing_number)).all()
    rows = plan_package(((row.row_number, row.cells) for row in content), supplier.id, numbers)
    return PackagePreview(supplier.id, supplier.name, rows)


def _read_confirmation(raw: str) -> tuple[int, int, list[list[object]]]:
    """(supplier id, skipped rows, rows) from `PackagePreview.confirmation`."""
    try:
        data = json.loads(raw)
        supplier, skipped, rows = data["supplier"], data["skipped"], data["rows"]
        valid = (
            type(supplier) is int
            and type(skipped) is int
            and 0 <= skipped <= MAX_JOB_ROWS
            and type(rows) is list
            and 0 < len(rows) <= MAX_JOB_ROWS
            and all(
                type(row) is list and len(row) == len(_ROW_KEYS) + 1 and type(row[-1]) is int
                for row in rows
            )
        )
    except (ValueError, TypeError, KeyError, RecursionError):
        valid = False
    if not valid:
        raise AppError(INVALID_PACKAGE)
    return supplier, skipped, rows


def create_package(session: Session, raw: str, user: str) -> tuple[int, int]:
    """Create every previewed job, or none: (jobs created, rows skipped).

    Raises AppError(INVALID_PACKAGE), AppError(UNKNOWN_PACKAGE_SUPPLIER) or
    AppError(PACKAGE_CHANGED); nothing is stored then.
    """
    supplier_id, skipped, rows = _read_confirmation(raw)
    with session.begin():
        session.execute(update(Job).where(Job.job_id == "").values(job_id=""))  # write lock
        if not 0 < supplier_id < 2**63 or session.get(Supplier, supplier_id) is None:
            raise AppError(UNKNOWN_PACKAGE_SUPPLIER)
        existing = Counter(drawing_key(n) for n in session.scalars(select(Job.drawing_number)))
        jobs = []
        for row in rows:
            data = dict(zip(_ROW_KEYS, row, strict=False)) | {"supplier": str(supplier_id)}
            result = validate_new_job(data, {supplier_id})
            if not result.ok:
                raise AppError(INVALID_PACKAGE)
            if existing[drawing_key(result.job.drawing_number)] != row[-1]:
                raise AppError(PACKAGE_CHANGED)
            jobs.append(result.job)
        for new in jobs:
            session.add(
                Job(
                    job_id=format_job_id(next_value(session, JOB_SEQUENCE)),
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
    return len(jobs), skipped

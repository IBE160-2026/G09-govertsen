"""The job package use cases (PRD FR-31). The preview only reads."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from pts.db.tables import Job, Supplier
from pts.domain.job_package import PackageRow, plan_package
from pts.excel.package_reader import read_job_package
from pts.services.errors import AppError, FileRejected

UNKNOWN_PACKAGE_SUPPLIER = "unknown_package_supplier"


@dataclass(frozen=True)
class PackagePreview:
    supplier_id: int
    supplier_name: str
    rows: tuple[PackageRow, ...]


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

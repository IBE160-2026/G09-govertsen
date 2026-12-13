"""Receive a returned supplier file (PRD FR-11, FR-12; AD-1, AD-2, AD-10).

Story 3.1 runs the file checks F1 to F4 and keeps an accepted file in the upload folder.
The pending import, F5 and the one-pending-import rule come with Story 3.2.
"""

import logging
import os
import uuid
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from pts.clock import Clock
from pts.db.tables import Export, Supplier
from pts.domain.file_checks import F3, UNKNOWN_EXPORT_ID, FileProblem
from pts.excel.reader import read_supplier_file
from pts.services.errors import AppError, FileRejected
from pts.settings import Settings

logger = logging.getLogger("pts")

# The accepted file could not be saved; nothing is left in the upload folder.
UPLOAD_FAILED = "upload_failed"

STORED_SUFFIX = ".xlsx"


@dataclass(frozen=True)
class AcceptedUpload:
    file_name: str  # the name the planner uploaded, shown only
    export_id: str
    supplier_name: str
    row_count: int  # job rows in the file
    stored_name: str  # the generated name in `Settings.upload_dir`


def receive_upload(
    session: Session, settings: Settings, clock: Clock, file_name: str, data: bytes
) -> AcceptedUpload:
    """Check the file and keep it when it passes F1 to F4 (FR-12).

    The reader runs F1, F2, F4 and a missing or differing Export ID; this function adds an
    unknown Export ID (F3), one that is not in the `export` table. A rejected file raises
    FileRejected with every problem and is never written. An accepted file is written to
    a temporary name in the upload folder and renamed to a generated name, never to the
    uploaded name. Raises AppError(UPLOAD_FAILED), with the cause chained, when it cannot
    be saved. Job data and exports are only read.
    """
    content = read_supplier_file(file_name, data)
    if isinstance(content, list):
        raise FileRejected(content)
    with session.begin():
        supplier_name = session.scalar(
            select(Supplier.name)
            .join(Export, Export.supplier_id == Supplier.id)
            .where(Export.export_id == content.export_id)
        )
    if supplier_name is None:
        raise FileRejected([FileProblem(F3, UNKNOWN_EXPORT_ID, {"export_id": content.export_id})])
    stored_name = _save(settings.upload_dir, clock, data)
    return AcceptedUpload(
        file_name, content.export_id, supplier_name, len(content.rows), stored_name
    )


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
        try:
            temporary.unlink(missing_ok=True)
        except OSError:  # the original error matters more; it is raised below
            logger.exception("Could not remove %s after a failed upload", temporary)
        raise AppError(UPLOAD_FAILED) from error
    return stored_name

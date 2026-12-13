"""Reading the import log (PRD FR-21; AD-3). Reads only; nothing here reads job data."""

import json
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from pts.db.tables import ImportLog
from pts.domain.approval import evaluation_from_snapshot
from pts.domain.change_view import ChangeView, build_change_view

MAX_ID = 2**63 - 1  # the largest id SQLite can hold


@dataclass(frozen=True)
class LogEntry:
    import_id: int
    decided_at: datetime
    uploaded_at: datetime
    user: str
    result: str
    file_name: str
    export_id: str
    supplier_name: str
    changed_count: int
    rejected_count: int
    warning_count: int


@dataclass(frozen=True)
class ReportedRevision:
    """What one row reported, beside the job's revision when the import was decided."""

    row_number: int
    job_id: str | None
    reported: str | None
    current: str | None


@dataclass(frozen=True)
class DecidedImport:
    entry: LogEntry
    view: ChangeView  # as it was when the import was decided
    revisions: tuple[ReportedRevision, ...]


def _entry(row: ImportLog) -> LogEntry:
    return LogEntry(**{name: getattr(row, name) for name in LogEntry.__dataclass_fields__})


def list_log(session: Session) -> list[LogEntry]:
    """Every decided import, newest first."""
    rows = session.scalars(
        select(ImportLog).order_by(ImportLog.decided_at.desc(), ImportLog.import_id.desc())
    )
    return [_entry(row) for row in rows]


def get_log_entry(session: Session, import_id: int) -> DecidedImport | None:
    """One decided import with its stored change view, or None."""
    if not 0 < import_id <= MAX_ID:
        return None
    row = session.get(ImportLog, import_id)
    if row is None:
        return None
    kept = json.loads(row.snapshot)
    revisions = tuple(
        ReportedRevision(
            item["row_number"],
            item["job_id"],
            item["reported_revision"],
            item["labels"].get("revision"),
        )
        for item in kept["rows"]
    )
    return DecidedImport(_entry(row), build_change_view(evaluation_from_snapshot(kept)), revisions)

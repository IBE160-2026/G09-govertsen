"""Supplier file rules (PRD FR-6, FR-8; AD-5, AD-13). Pure: plain values in, plain values out."""

from collections.abc import Mapping
from datetime import date

from pts.domain.fields import (
    EXPORT_DATE_FIELD,
    EXPORT_ID_FIELD,
    FILE_FIELDS,
    NEW_REVISION_NOTE,
    REVISION_NOTE_FIELD,
    FieldType,
)


def format_export_id(export_date: date, number: int) -> str:
    """`EXP-yyyymmdd-nnnn`; `number` comes from the one global export sequence."""
    return f"EXP-{export_date:%Y%m%d}-{number:04d}"


def export_sort_key(room: str, drawing_number: str, job_id: str) -> tuple[str, str, str]:
    """Rows are sorted by room, then drawing number, then Job ID, ignoring case (FR-6, AD-7)."""
    return (room.casefold(), drawing_number.casefold(), job_id.casefold())


def export_row(
    job_values: Mapping[str, object],
    export_id: str,
    export_date: date,
    new_revision: bool = False,
) -> dict:
    """One file row as canonical values keyed by registry key, in FR-7 column order (FR-8).

    `job_values` holds the job's canonical values, with the supplier as its name.
    `new_revision` is the job's new-revision mark: the revision note is NEW_REVISION_NOTE
    then, and empty otherwise (FR-10). An empty *Stoppet* is no (AD-13).
    """
    row: dict[str, object] = {}
    for spec in FILE_FIELDS:
        if spec is EXPORT_ID_FIELD:
            value = export_id
        elif spec is EXPORT_DATE_FIELD:
            value = export_date
        elif spec is REVISION_NOTE_FIELD:
            value = NEW_REVISION_NOTE if new_revision else None
        elif spec.type is FieldType.YES_NO:
            value = bool(job_values.get(spec.key))
        else:
            value = job_values.get(spec.key)
        row[spec.key] = value
    return row

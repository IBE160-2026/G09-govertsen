"""Compare a returned file with its export and the current jobs (PRD FR-8, FR-15a; AD-3,
AD-13, AD-14). Pure: plain values in, plain values out.

Three values meet per editable field: F, the file's value; E, the exported value; and D,
the job's current value. Each is canonical (AD-13), so equality is plain `==` on
canonical values. Every field falls into one of the five FR-15a cases, and one function,
`evaluate_import`, returns the case per field and the exact write list per row. The view,
the counts and later the approval use only that list (AD-14).

The row rules (Story 3.5) and the warnings (Story 3.6) are added to `evaluate_import`
and to `RowEvaluation`; nothing here rejects a row or warns.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time
from decimal import Decimal
from enum import IntEnum, StrEnum
from typing import Protocol

from pts.domain.cells import EMPTY_CELL, CellKind, RawCell
from pts.domain.fields import (
    CHOICE_LABELS,
    FILE_FIELDS,
    INVALID,
    YES_NO_LABELS,
    Field,
    FieldType,
    FileColumn,
    Invalid,
    date_error,
    normalize_date,
    normalize_text,
    text_error,
)

# The fields a supplier may change, in file column order (AD-6).
EDITABLE_FIELDS: tuple[Field, ...] = tuple(
    spec for spec in FILE_FIELDS if spec.file_column is FileColumn.EDITABLE
)

JOB_ID_KEY = "job_id"
SUPPLIER_KEY = "supplier"


class Case(IntEnum):
    """The FR-15a case of one field. Only NO_CHANGE and APPLIED occur in Core."""

    NO_CHANGE = 1  # D = E, F = E
    APPLIED = 2  # D = E, F ≠ E: the file value is written
    PTS_KEPT = 3  # D ≠ E, F = E: the PTS value is kept
    CONFLICT = 4  # D ≠ E, F ≠ E, F ≠ D: the planner chooses (Extension); nothing written
    ALREADY_EQUAL = 5  # D ≠ E, F = D: nothing to write


class Match(StrEnum):
    """Whether a file row's job can be compared. Only MATCHED rows get comparisons."""

    MATCHED = "matched"
    UNKNOWN_JOB = "unknown_job"  # no job with the row's Job ID, or no readable Job ID
    OTHER_SUPPLIER = "other_supplier"  # the job belongs to another supplier than the import
    NOT_IN_EXPORT = "not_in_export"  # the job was not in the import's export


@dataclass(frozen=True)
class FieldComparison:
    """One editable field of a matched row: its case and the three canonical values.

    `file` is INVALID when the file cell has no canonical form; `case` is None then, and
    the field is never written.
    """

    case: Case | None
    export: object  # E
    current: object  # D
    file: object  # F, or INVALID

    @property
    def invalid(self) -> bool:
        return self.file is INVALID


@dataclass(frozen=True)
class Write:
    """One value to write to a job on approval: the field, D and F."""

    field: str
    old: object
    new: object


@dataclass(frozen=True)
class RowEvaluation:
    """One job row of the file. An unmatched row has no fields and no writes."""

    row_number: int  # the Excel row
    job_id: str | None  # the row's Job ID as text; None when the cell holds none
    match: Match
    fields: Mapping[str, FieldComparison] = field(default_factory=dict)
    writes: tuple[Write, ...] = ()

    @property
    def matched(self) -> bool:
        return self.match is Match.MATCHED


@dataclass(frozen=True)
class ImportEvaluation:
    """Every job row of an import, in Excel row order."""

    rows: tuple[RowEvaluation, ...]


class FileRowCells(Protocol):
    """A job row of the file: its Excel row number and a raw cell per registry key."""

    row_number: int
    cells: Mapping[str, RawCell]


def normalize_file_cell(spec: Field, raw: RawCell) -> object:
    """The canonical value of a file cell for the editable field `spec` (AD-13).

    Returns the canonical value, None for an empty value, or INVALID. An empty cell and
    text that `normalize_text` makes None (only whitespace or invisible characters) are
    empty for every type (`_is_empty`). An empty *Stoppet* is false.
    """
    if spec.type is FieldType.DATE:
        return _file_date(raw)
    if spec.type is FieldType.DECIMAL:
        return _file_decimal(raw)
    if spec.type is FieldType.YES_NO:
        return _file_yes_no(raw)
    if spec.type is FieldType.CHOICE:
        return _file_choice(spec, raw)
    if spec.type is FieldType.TEXT:
        return _file_text(spec, raw)
    return INVALID  # no other type is editable in the file


def _is_empty(raw: RawCell) -> bool:
    """An empty cell, or text of only whitespace or invisible characters: one rule for all."""
    if raw.kind is CellKind.EMPTY:
        return True
    return raw.kind is CellKind.TEXT and normalize_text(raw.value) is None


def _file_date(raw: RawCell) -> date | None | Invalid:
    """A date cell, a datetime at 00:00, or text in `dd.mm.yyyy` or `yyyy-mm-dd`."""
    if _is_empty(raw):
        return None
    value = raw.value
    if raw.kind is CellKind.DATE:
        if isinstance(value, datetime):  # before date: a datetime is a date
            if value.time() != time(0, 0):
                return INVALID
            value = value.date()
        elif type(value) is not date:  # a time or a duration
            return INVALID
    elif raw.kind is CellKind.TEXT:
        value = normalize_date(value)
        if not isinstance(value, date):
            return value
    else:
        return INVALID
    return INVALID if date_error(value) else value


def _file_decimal(raw: RawCell) -> Decimal | None | Invalid:
    """Only a number cell is a number (R8): text, a formula, a bool or an error is not."""
    if _is_empty(raw):
        return None
    if raw.kind is CellKind.NUMBER and isinstance(raw.value, Decimal) and raw.value.is_finite():
        return canonical_decimal(raw.value)
    return INVALID


def canonical_decimal(value: Decimal) -> Decimal:
    """One form per number: no trailing zeros, no positive exponent (64.50 → 64.5, 1E+2 → 100).

    `str()` of the result is plain digits, except below 1E-6, where Decimal itself writes an
    exponent (0.0000001 → «1E-7»); such a weight is not a real one.
    """
    return Decimal(format(value.normalize(), "f"))


def _file_yes_no(raw: RawCell) -> bool | Invalid:
    """«Ja» or «Nei», trimmed and ignoring case; empty is «Nei». A bool cell is not text."""
    if _is_empty(raw):
        return False
    if raw.kind is CellKind.TEXT:
        text = normalize_text(raw.value)
        for value, label in YES_NO_LABELS.items():
            if isinstance(text, str) and text.casefold() == label.casefold():
                return value
    return INVALID


def _file_choice(spec: Field, raw: RawCell) -> str | None | Invalid:
    """The English value of a Norwegian label, trimmed and ignoring case."""
    if _is_empty(raw):
        return None
    if raw.kind is CellKind.TEXT:
        text = normalize_text(raw.value)
        for value, label in CHOICE_LABELS[spec.key].items():
            if isinstance(text, str) and text.casefold() == label.casefold():
                return value
    return INVALID


def _file_text(spec: Field, raw: RawCell) -> str | None | Invalid:
    """Text as stored; a formula is plain text (AD-10) and a number its decimal text."""
    if _is_empty(raw):
        return None
    if raw.kind in (CellKind.TEXT, CellKind.FORMULA):
        text = normalize_text(raw.value)
    elif raw.kind is CellKind.NUMBER and isinstance(raw.value, Decimal):
        text = format(raw.value, "f")
    else:
        return INVALID
    if isinstance(text, str) and text_error(spec, text):
        return INVALID
    return text


def compare_field(export: object, current: object, file: object) -> Case | None:
    """The FR-15a case of canonical E, D and F; None when F is INVALID."""
    if file is INVALID:
        return None
    if current == export:
        return Case.NO_CHANGE if file == export else Case.APPLIED
    if file == export:
        return Case.PTS_KEPT
    if file == current:
        return Case.ALREADY_EQUAL
    return Case.CONFLICT


def row_job_id(row: FileRowCells) -> str | None:
    """The Job ID a file row names, as trimmed text; None when the cell holds no text."""
    cell = row.cells.get(JOB_ID_KEY)
    if cell is None or cell.kind is not CellKind.TEXT:
        return None
    text = normalize_text(cell.value)
    return text if isinstance(text, str) else None


def evaluate_import(
    rows: Sequence[FileRowCells],
    export_values: Mapping[str, Mapping[str, object]],
    jobs: Mapping[str, Mapping[str, object]],
    supplier: str,
) -> ImportEvaluation:
    """The case per editable field and the write list of every row (FR-15a, AD-14).

    `export_values` maps each Job ID of the export to its canonical exported values (E).
    `jobs` maps Job IDs to the jobs' current canonical values (D), in the form of
    `export_row`, with the supplier as its name. `supplier` is the import's supplier name.
    A row whose job is unknown, belongs to another supplier or was not in the export is
    marked and not compared. Only case 2 writes, as `(field, D, F)`.
    """
    return ImportEvaluation(
        tuple(_evaluate_row(row, export_values, jobs, supplier) for row in rows)
    )


def _evaluate_row(
    row: FileRowCells,
    export_values: Mapping[str, Mapping[str, object]],
    jobs: Mapping[str, Mapping[str, object]],
    supplier: str,
) -> RowEvaluation:
    job_id = row_job_id(row)
    current = jobs.get(job_id) if job_id is not None else None
    if current is None:
        return RowEvaluation(row.row_number, job_id, Match.UNKNOWN_JOB)
    if current.get(SUPPLIER_KEY) != supplier:
        return RowEvaluation(row.row_number, job_id, Match.OTHER_SUPPLIER)
    exported = export_values.get(job_id)
    if exported is None:
        return RowEvaluation(row.row_number, job_id, Match.NOT_IN_EXPORT)

    fields: dict[str, FieldComparison] = {}
    writes: list[Write] = []
    for spec in EDITABLE_FIELDS:
        e, d = exported.get(spec.key), current.get(spec.key)
        f = normalize_file_cell(spec, row.cells.get(spec.key, EMPTY_CELL))
        case = compare_field(e, d, f)
        fields[spec.key] = FieldComparison(case, e, d, f)
        if case is Case.APPLIED:
            writes.append(Write(spec.key, d, f))
    return RowEvaluation(row.row_number, job_id, Match.MATCHED, fields, tuple(writes))

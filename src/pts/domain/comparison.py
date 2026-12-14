"""Compare a returned file with its export and the current jobs (PRD FR-8, FR-15a; AD-3,
AD-13, AD-14). Pure: plain values in, plain values out.

Three values meet per editable field: F, the file's value; E, the exported value; and D,
the job's current value. Each is canonical (AD-13), so equality is plain `==` on
canonical values. Every field falls into one of the five FR-15a cases, and one function,
`evaluate_import`, returns the case per field and the exact write list per row. The view,
the counts and later the approval use only that list (AD-14).

`evaluate_import` also rejects rows under the rules of `row_rules` (FR-13). A rejected row
has no writes. It adds the warnings of `warnings` and applies FR-30: with *Stoppet* = *Nei*
the file's stop reason is ignored, and the write list clears the job's reason.
"""

import json
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time
from decimal import Decimal
from enum import IntEnum, StrEnum
from typing import Protocol

from pts.domain import row_rules
from pts.domain.cells import EMPTY_CELL, CellKind, RawCell
from pts.domain.fields import (
    CHOICE_LABELS,
    FILE_FIELDS,
    INVALID,
    STAGE_KEYS,
    YES_NO_LABELS,
    Field,
    FieldType,
    FileColumn,
    Invalid,
    canonical_to_text,
    date_error,
    normalize_date,
    normalize_text,
    text_error,
)
from pts.domain.row_rules import RuleResult
from pts.domain.warnings import (
    CHANGED_BY_HAND,
    CHANGED_BY_IMPORT,
    CHANGED_IN_PTS,
    KEPT_AFTER_HAND,
    KEPT_AFTER_IMPORT,
    KEPT_IN_PTS,
    STAGE_REMOVED,
    W12,
    W14,
    W15,
    reported_revision,
    row_warnings,
    stage_warnings,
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


@dataclass(frozen=True)
class Cause:
    """The latest change of one field of a job: what W14 or W15 names (FR-14b)."""

    by_hand: bool  # a manual update; otherwise an approved import
    day: date
    user: str
    seq: int = 0  # the history number of the change


# The key of the joint decision on *Stoppet*, stop reason and comment (FR-15b).
STOP_CONFLICT = "stop"


@dataclass(frozen=True)
class Choice:
    """The planner's stored choice and the PTS values it was made on."""

    use_file: bool
    seen: str


@dataclass(frozen=True)
class ConflictValue:
    field: str
    current: object  # D
    file: object  # F


@dataclass(frozen=True)
class Conflict:
    """One decision of one row: a conflict field, or the joint one (`STOP_CONFLICT`)."""

    key: str
    fields: tuple[ConflictValue, ...]  # the fields the decision writes
    seen: str
    use_file: bool | None  # None until the planner chooses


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
    """One job row of the file. An unmatched row has no fields; a rejected row no writes."""

    row_number: int  # the Excel row
    job_id: str | None  # the row's Job ID as text; None when the cell holds none
    match: Match
    fields: Mapping[str, FieldComparison] = field(default_factory=dict)
    writes: tuple[Write, ...] = ()
    rejections: tuple[RuleResult, ...] = ()  # every broken rule, in rule order
    warnings: tuple[RuleResult, ...] = ()  # never stops a row from being applied
    ignored_stop_reason: bool = False  # FR-30, on a row that is applied
    closed: bool = False  # the job is closed: nothing is written (FR-29a)
    reported_revision: str | None = None  # FR-16
    revision_cell: RawCell | None = None  # the cell itself, to show what it held
    conflicts: tuple[Conflict, ...] = ()  # case 4, on a row that could be applied

    @property
    def has_conflicts(self) -> bool:
        return any(conflict.use_file is None for conflict in self.conflicts)

    @property
    def matched(self) -> bool:
        return self.match is Match.MATCHED

    @property
    def rejected(self) -> bool:
        return bool(self.rejections)


@dataclass(frozen=True)
class ImportEvaluation:
    """Every job row of an import, in Excel row order."""

    rows: tuple[RowEvaluation, ...]
    missing: tuple[str, ...] = ()  # open jobs of the export without a row (W13)
    file_warnings: tuple[RuleResult, ...] = ()  # about the whole file (W9)

    @property
    def has_conflicts(self) -> bool:
        """A conflict has no choice yet, so the import cannot be approved."""
        return any(row.has_conflicts for row in self.rows)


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
    closed: Collection[str] = (),
    today: date | None = None,
    causes: Mapping[tuple[str, str], Cause] | None = None,
    choices: Mapping[tuple[int, str], Choice] | None = None,
) -> ImportEvaluation:
    """The case per editable field, the broken rules and the write list of every row
    (FR-13, FR-15a, AD-14).

    `export_values` maps each Job ID of the export to its canonical exported values (E).
    `jobs` maps Job IDs to the jobs' current canonical values (D), in the form of
    `export_row`, with the supplier as its name. `supplier` is the import's supplier name.
    A row whose job is unknown, belongs to another supplier or was not in the export is
    marked, rejected (R6) and not compared. A Job ID in more than one row rejects all of
    them (R7). Only case 2 of a row without a broken rule writes, as `(field, D, F)`; FR-30
    may add the clearing of the stop reason. Every compared row gets its warnings. A row of
    a job in `closed` is checked but writes nothing.
    """
    rows_by_job: dict[str, list[int]] = {}
    for job_id, row_number in ((row_job_id(row), row.row_number) for row in rows):
        if job_id is not None:
            rows_by_job.setdefault(job_id, []).append(row_number)
    missing = tuple(
        job_id
        for job_id in sorted(export_values)
        if job_id not in rows_by_job
        and job_id not in closed
        and jobs.get(job_id, {}).get(SUPPLIER_KEY) == supplier
    )
    return ImportEvaluation(
        tuple(
            _evaluate_row(
                row, export_values, jobs, supplier, rows_by_job, closed, today, causes, choices
            )
            for row in rows
        ),
        missing,
    )


def _match(
    job_id: str | None,
    export_values: Mapping[str, Mapping[str, object]],
    jobs: Mapping[str, Mapping[str, object]],
    supplier: str,
) -> tuple[Match, RuleResult | None]:
    """Whether the row's job can be compared, and the R6 result when it cannot."""
    R6 = row_rules.R6
    if job_id is None:
        return Match.UNKNOWN_JOB, RuleResult(R6, row_rules.NO_JOB_ID)
    current = jobs.get(job_id)
    if current is None:
        return Match.UNKNOWN_JOB, RuleResult(R6, row_rules.UNKNOWN_JOB)
    if current.get(SUPPLIER_KEY) != supplier:
        values = {"supplier": supplier}
        return Match.OTHER_SUPPLIER, RuleResult(R6, row_rules.OTHER_SUPPLIER, values)
    if job_id not in export_values:
        return Match.NOT_IN_EXPORT, RuleResult(R6, row_rules.NOT_IN_EXPORT)
    return Match.MATCHED, None


def _evaluate_row(
    row: FileRowCells,
    export_values: Mapping[str, Mapping[str, object]],
    jobs: Mapping[str, Mapping[str, object]],
    supplier: str,
    rows_by_job: Mapping[str, Sequence[int]],
    closed_jobs: Collection[str],
    today: date | None,
    causes: Mapping[tuple[str, str], Cause] | None,
    choices: Mapping[tuple[int, str], Choice] | None,
) -> RowEvaluation:
    job_id = row_job_id(row)
    values = {
        spec.key: normalize_file_cell(spec, row.cells.get(spec.key, EMPTY_CELL))
        for spec in EDITABLE_FIELDS
    }
    match, unmatched = _match(job_id, export_values, jobs, supplier)
    rejections = row_rules.value_rules(row.cells, values)
    if unmatched is not None:
        rejections.append(unmatched)
    same_job = rows_by_job.get(job_id, ()) if job_id is not None else ()
    if len(same_job) > 1:
        duplicate = {"rows": tuple(same_job)}
        rejections.append(RuleResult(row_rules.R7, row_rules.DUPLICATE_JOB_ID, duplicate))
    rejections.sort(key=lambda result: result.rule)  # «R1» to «R9»; equal rules keep order

    if match is not Match.MATCHED:
        return RowEvaluation(
            row.row_number,
            job_id,
            match,
            rejections=tuple(rejections),
            reported_revision=reported_revision(row.cells),
            revision_cell=row.cells.get("revision"),
        )

    exported, current = export_values[job_id], jobs[job_id]
    warnings = row_warnings(row.cells, exported, current, values["expected_delivery_date"])
    ignored = values["stopped"] is False and values["stop_reason"] not in (None, INVALID)
    if values["stopped"] is False and values["stop_reason"] is not INVALID:
        values["stop_reason"] = None  # FR-30: the reason follows *Stoppet*

    closed = job_id in closed_jobs
    applied = not rejections and not closed
    fields: dict[str, FieldComparison] = {}
    writes: list[Write] = []
    for key, f in values.items():
        e, d = exported.get(key), current.get(key)
        case = compare_field(e, d, f)
        fields[key] = FieldComparison(case, e, d, f)
        if case is Case.APPLIED and applied:
            writes.append(Write(key, d, f))
    conflicts: tuple[Conflict, ...] = ()
    if applied:
        conflicts = _conflicts(row.row_number, job_id, fields, current, causes or {}, choices or {})
        writes = _decided(writes, conflicts)
    _clear_stop_reason(writes, current)
    # While the joint decision is open, what the job would become is not known.
    undecided = any(c.key == STOP_CONFLICT and c.use_file is None for c in conflicts)
    if not undecided and (broken := _stop_rules_after(writes, current)):
        rejections.extend(broken)
        rejections.sort(key=lambda result: result.rule)
        writes, conflicts = [], ()
    if not closed:
        written = {write.field for write in writes}
        chosen = {value.field for conflict in conflicts for value in conflict.fields}
        for key, compared in fields.items():
            if compared.case in (Case.PTS_KEPT, Case.CONFLICT):
                kept = compared.case is Case.PTS_KEPT and key not in chosen
                cause = (causes or {}).get((job_id, key))
                warnings.append(_later_change(key, compared, cause, kept))
        if not rejections:
            warnings.extend(_stage_order(fields, writes, written, current, today))
    return RowEvaluation(
        row.row_number,
        job_id,
        match,
        fields,
        tuple(writes),
        tuple(rejections),
        tuple(warnings),
        ignored and applied,
        closed,
        reported_revision(row.cells),
        row.cells.get("revision"),
        conflicts,
    )


def _conflicts(
    row_number: int,
    job_id: str,
    fields: Mapping[str, FieldComparison],
    current: Mapping[str, object],
    causes: Mapping[tuple[str, str], Cause],
    choices: Mapping[tuple[int, str], Choice],
) -> tuple[Conflict, ...]:
    """The decisions of one row, in file column order (FR-15b)."""
    in_conflict = [key for key, compared in fields.items() if compared.case is Case.CONFLICT]
    stopped = fields.get("stopped")
    if stopped is not None and stopped.case is Case.APPLIED and stopped.file is False:
        # FR-30 clears the reason with this write, so there is nothing to choose about it.
        in_conflict = [key for key in in_conflict if key != "stop_reason"]
    units: dict[str, list[str]] = {}
    for key in in_conflict:
        if key in _STOP_GROUP:
            units[STOP_CONFLICT] = _stop_fields(fields, current)
        else:
            units[key] = [key]
    found = []
    for unit, names in units.items():
        values = tuple(ConflictValue(n, fields[n].current, fields[n].file) for n in names)
        latest = {n: getattr(causes.get((job_id, n)), "seq", 0) for n in names}
        seen = json.dumps([[n, canonical_to_text(fields[n].current), latest[n]] for n in names])
        choice = choices.get((row_number, unit))
        use_file = choice.use_file if choice is not None and choice.seen == seen else None
        found.append(Conflict(unit, values, seen, use_file))
    return tuple(found)


def _stop_fields(fields: Mapping[str, FieldComparison], current: Mapping[str, object]) -> list[str]:
    """What *Use file value* writes of the joint decision. A value the supplier did not
    touch is kept (case 3), unless keeping it would give a job that breaks R2 or FR-30;
    then every value the two sides differ in is taken from the file."""
    differing = [
        name
        for name, compared in fields.items()
        if name in _STOP_GROUP and compared.current != compared.file
    ]
    touched = [name for name in differing if fields[name].case is not Case.PTS_KEPT]
    writes = [Write(name, fields[name].current, fields[name].file) for name in touched]
    _clear_stop_reason(writes, current)
    after = dict(current) | {write.field: write.new for write in writes}
    reason_left = after.get("stopped") is not True and after.get("stop_reason") is not None
    return differing if reason_left or _stop_rules_after(writes, current) else touched


def _decided(writes: list[Write], conflicts: tuple[Conflict, ...]) -> list[Write]:
    """The writes with the decisions applied: only *Use file value* writes."""
    decided = {value.field for conflict in conflicts for value in conflict.fields}
    result = [write for write in writes if write.field not in decided]
    result += [
        Write(value.field, value.current, value.file)
        for conflict in conflicts
        if conflict.use_file
        for value in conflict.fields
    ]
    order = [spec.key for spec in EDITABLE_FIELDS]
    return sorted(result, key=lambda write: order.index(write.field))


def _later_change(
    key: str, compared: FieldComparison, cause: Cause | None, kept: bool
) -> RuleResult:
    """W14 or W15 for a field PTS changed after the export (FR-14b). `kept`: the supplier
    did not touch the cell, so the PTS value stays."""
    values = {"field": key, "current": compared.current, "value": compared.file}
    if cause is None:
        return RuleResult(W15, KEPT_IN_PTS if kept else CHANGED_IN_PTS, values)
    values |= {"time": cause.day, "user": cause.user}
    if cause.by_hand:
        return RuleResult(W15, KEPT_AFTER_HAND if kept else CHANGED_BY_HAND, values)
    return RuleResult(W14, KEPT_AFTER_IMPORT if kept else CHANGED_BY_IMPORT, values)


def _stage_order(
    fields: Mapping[str, FieldComparison],
    writes: list[Write],
    written: Collection[str],
    current: Mapping[str, object],
    today: date | None,
) -> list[RuleResult]:
    """W12 on the job as it would look after the import, and for a removed stage date."""
    after = dict(current) | {write.field: write.new for write in writes}
    found = stage_warnings(after, today)
    for key in STAGE_KEYS:
        compared = fields.get(key)
        if compared is None or compared.file is not None or compared.current is None:
            continue
        if compared.case is Case.CONFLICT and key not in written:  # nothing removed unchosen
            continue
        if compared.export is not None:  # the supplier emptied the cell
            values = {"field": key, "current": compared.current}
            found.append(RuleResult(W12, STAGE_REMOVED, values))
    return found


_STOP_GROUP = frozenset({"stopped", "stop_reason", "comment"})


def _stop_rules_after(writes: list[Write], current: Mapping[str, object]) -> list[RuleResult]:
    """R2 on the job as it would be after the writes: a value kept in PTS (for example a
    comment removed by hand) must not leave a stopped job without its reason or comment."""
    if not any(write.field in _STOP_GROUP for write in writes):
        return []
    after = dict(current) | {write.field: write.new for write in writes}
    if after.get("stopped") is not True:
        return []
    if after.get("stop_reason") is None:
        return [RuleResult(row_rules.R2, row_rules.MISSING_STOP_REASON)]
    if after.get("stop_reason") == "other" and after.get("comment") is None:
        return [RuleResult(row_rules.R2, row_rules.MISSING_OTHER_COMMENT)]
    return []


def _clear_stop_reason(writes: list[Write], current: Mapping[str, object]) -> None:
    """FR-30: a write of *Stoppet* = *Nei* always clears the job's stop reason."""
    keys = [write.field for write in writes]
    reason = current.get("stop_reason")
    stops = any(write.field == "stopped" and write.new is False for write in writes)
    if stops and reason is not None and "stop_reason" not in keys:
        writes.insert(keys.index("stopped") + 1, Write("stop_reason", reason, None))

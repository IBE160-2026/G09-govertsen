"""The warnings of a returned file: W8, W10 and W11 (Core) and W12 to W15 (PRD FR-14, AD-8).

Pure. A warning never rejects a row or changes what is written. Each is a `RuleResult`:
a rule ID, a code and named values; the Norwegian messages live in the web layer.
"""

from collections.abc import Mapping
from datetime import date, datetime, time

from pts.domain.cells import CellKind, RawCell, raw_to_text
from pts.domain.fields import (
    EXPORT_ID_FIELD,
    FILE_FIELDS,
    INVALID,
    STAGE_KEYS,
    Field,
    FieldType,
    FileColumn,
    normalize_date,
    normalize_text,
)
from pts.domain.revisions import same_revision
from pts.domain.row_rules import RuleResult

W8, W10, W11 = "W8", "W10", "W11"
W9 = "W9"
W12, W13, W14, W15 = "W12", "W13", "W14", "W15"
OUTDATED_FILE = "outdated_file"  # W9: {"export_id", "latest_export_id", "supplier"}
# W15 when no history entry names the change: {"field", "current", "value"}.
CHANGED_IN_PTS = "changed_in_pts"
KEPT_IN_PTS = "kept_in_pts"

# W12: {"field", "earlier"}, {"field", "date", "earlier", "earlier_date"},
# {"field", "date"} and {"field", "current"}. Fields are registry keys.
STAGE_WITHOUT_EARLIER = "stage_without_earlier"
STAGE_BEFORE_EARLIER = "stage_before_earlier"
STAGE_IN_FUTURE = "stage_in_future"
STAGE_REMOVED = "stage_removed"
MISSING_JOB = "missing_job"  # W13, no values
# W14 and W15: {"field", "current", "value", "time", "user"}.
CHANGED_BY_IMPORT = "changed_by_import"
CHANGED_BY_HAND = "changed_by_hand"
KEPT_AFTER_IMPORT = "kept_after_import"  # case 3: the same values as above
KEPT_AFTER_HAND = "kept_after_hand"

REVISION_MISMATCH = "revision_mismatch"  # {"value": RawCell, "current": revision}
LOCKED_CHANGED = "locked_changed"  # {"field": key, "exported": value, "value": RawCell}
DELAYED = "delayed"  # {"expected": date, "due": date}

# The locked columns W10 compares. The Export ID is checked by F3 and F5, and the Job ID
# is what matched the row to its job.
_COMPARED: tuple[Field, ...] = tuple(
    spec
    for spec in FILE_FIELDS
    if spec.file_column is FileColumn.LOCKED and spec.key not in (EXPORT_ID_FIELD.key, "job_id")
)


def stage_warnings(dates: Mapping[str, object], today: date | None) -> list[RuleResult]:
    """W12 on the stage dates as they would be (FR-14b): a stage without an earlier one, a
    date before an earlier stage's date, or a date after `today`."""
    found: list[RuleResult] = []
    empty: str | None = None  # the first stage without a date so far
    latest: tuple[date, str] | None = None
    for key in STAGE_KEYS:
        value = dates.get(key)
        if not isinstance(value, date):
            empty = empty or key
            continue
        if empty is not None:
            values = {"field": key, "earlier": empty}
            found.append(RuleResult(W12, STAGE_WITHOUT_EARLIER, values))
        if latest is not None and value < latest[0]:
            values = {"field": key, "date": value, "earlier": latest[1], "earlier_date": latest[0]}
            found.append(RuleResult(W12, STAGE_BEFORE_EARLIER, values))
        else:
            latest = (value, key)
        if today is not None and value > today:
            found.append(RuleResult(W12, STAGE_IN_FUTURE, {"field": key, "date": value}))
    return found


def outdated_warnings(export_id: str, latest_export_id: str, supplier: str) -> list[RuleResult]:
    """W9 for a whole import: a newer export exists for the supplier (FR-14b)."""
    if export_id == latest_export_id:
        return []
    values = {"export_id": export_id, "latest_export_id": latest_export_id, "supplier": supplier}
    return [RuleResult(W9, OUTDATED_FILE, values)]


def reported_revision(cells: Mapping[str, RawCell]) -> str | None:
    """The revision a row reported (FR-16), or None when its cell is empty.

    A cell that is no text, for example one Excel turned into a date, still reports a value:
    the cell's own text, which differs from any revision.
    """
    cell = cells.get("revision")
    value = None if cell is None else locked_value(FieldType.TEXT, cell)
    return raw_to_text(cell) if value is INVALID else value


def row_warnings(
    cells: Mapping[str, RawCell],
    exported: Mapping[str, object],
    current: Mapping[str, object],
    expected: object,
) -> list[RuleResult]:
    """The warnings of one row whose job can be compared, in rule order.

    `exported` and `current` are the job's exported and current values; `expected` is the
    row's canonical expected delivery date, None or INVALID. The reader gives a cell for
    every file column.
    """
    found: list[RuleResult] = []
    revision = cells.get("revision")
    if revision is not None:
        value = locked_value(FieldType.TEXT, revision)
        if not isinstance(value, str) or not same_revision(str(current["revision"]), value):
            values = {"value": revision, "current": current["revision"]}
            found.append(RuleResult(W8, REVISION_MISMATCH, values))
    for spec in _COMPARED:
        cell = cells.get(spec.key)
        if cell is None or locked_value(spec.type, cell) == exported.get(spec.key):
            continue
        values = {"field": spec.key, "exported": exported.get(spec.key), "value": cell}
        found.append(RuleResult(W10, LOCKED_CHANGED, values))
    due = current.get("due_date")
    if isinstance(expected, date) and isinstance(due, date) and expected > due:
        found.append(RuleResult(W11, DELAYED, {"expected": expected, "due": due}))
    return found


def locked_value(field_type: FieldType, cell: RawCell) -> object:
    """The canonical value of a locked cell, to compare with the export; INVALID when it
    has none. No input rules apply: an unchanged cell must never warn."""
    if cell.kind is CellKind.EMPTY:
        return None
    value = cell.value
    if field_type is FieldType.DATE:
        if cell.kind is CellKind.TEXT:
            return normalize_date(value)
        if isinstance(value, datetime):  # before date: a datetime is a date
            return value.date() if value.time() == time(0, 0) else INVALID
        return value if type(value) is date else INVALID
    if cell.kind in (CellKind.TEXT, CellKind.FORMULA):
        return normalize_text(value)
    if cell.kind is CellKind.NUMBER:
        return format(value.normalize(), "f")
    return INVALID

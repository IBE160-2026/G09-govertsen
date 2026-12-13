"""The row rejection rules of a returned file: R1, R2 and R5 to R9 (PRD FR-13, AD-8, AD-14).

Pure. A rule result is a rule ID, a code and named values; the Norwegian messages live in
the web layer. R1, R2, R5, R8 and R9 look at the file row only. R6 and R7 look at which
job the row names. Every broken rule of a row is returned.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field

from pts.domain.cells import EMPTY_CELL, CellKind, RawCell
from pts.domain.fields import (
    FIELDS_BY_KEY,
    INVALID,
    TOO_LONG,
    FieldType,
    normalize_text,
    text_error,
)

R1, R2, R5, R6, R7, R8, R9 = "R1", "R2", "R5", "R6", "R7", "R8", "R9"

# Codes. R1: values {"value": RawCell}.
UNKNOWN_STOPPED = "unknown_stopped"
UNKNOWN_STOP_REASON = "unknown_stop_reason"
# R2: no values.
MISSING_STOP_REASON = "missing_stop_reason"
MISSING_OTHER_COMMENT = "missing_other_comment"
# R5: {"field": registry key, "value": RawCell}.
INVALID_STAGE_DATE = "invalid_date"
# R6: UNKNOWN_JOB and NOT_IN_EXPORT have no values; OTHER_SUPPLIER has {"supplier": name}.
NO_JOB_ID = "no_job_id"
UNKNOWN_JOB = "unknown_job"
OTHER_SUPPLIER = "other_supplier"
NOT_IN_EXPORT = "not_in_export"
# R7: {"rows": the Excel rows with this Job ID}.
DUPLICATE_JOB_ID = "duplicate_job_id"
# R8: {"value": RawCell}.
WEIGHT_NOT_POSITIVE = "weight_not_positive"
WEIGHT_IS_TEXT = "weight_is_text"
WEIGHT_NOT_A_NUMBER = "weight_not_a_number"
# R9: COMMENT_TOO_LONG has {"length", "max_length"}; COMMENT_NOT_TEXT has {"value": RawCell}.
COMMENT_TOO_LONG = "comment_too_long"
COMMENT_CONTROL_CHARACTER = "comment_control_character"
COMMENT_NOT_TEXT = "comment_not_text"


@dataclass(frozen=True)
class RuleResult:
    """One broken rule of one row."""

    rule: str
    code: str
    values: Mapping[str, object] = field(default_factory=dict)


def value_rules(cells: Mapping[str, RawCell], values: Mapping[str, object]) -> list[RuleResult]:
    """R1, R2, R5, R8 and R9 of one file row, in rule order.

    `values` maps each editable field to its canonical file value or INVALID; `cells` are
    the raw cells, for the values a message shows.
    """

    def raw(key: str) -> RawCell:
        return cells.get(key, EMPTY_CELL)

    found: list[RuleResult] = []
    stopped, reason = values.get("stopped"), values.get("stop_reason")
    if stopped is INVALID:
        found.append(RuleResult(R1, UNKNOWN_STOPPED, {"value": raw("stopped")}))
    if reason is INVALID:
        found.append(RuleResult(R1, UNKNOWN_STOP_REASON, {"value": raw("stop_reason")}))
    if stopped is True and reason is None:
        found.append(RuleResult(R2, MISSING_STOP_REASON))
    if stopped is True and reason == "other" and values.get("comment") is None:
        found.append(RuleResult(R2, MISSING_OTHER_COMMENT))
    for key, value in values.items():
        if value is INVALID and FIELDS_BY_KEY[key].type is FieldType.DATE:
            found.append(RuleResult(R5, INVALID_STAGE_DATE, {"field": key, "value": raw(key)}))
    weight = values.get("weight")
    if weight is INVALID:
        code = WEIGHT_IS_TEXT if raw("weight").kind is CellKind.TEXT else WEIGHT_NOT_A_NUMBER
        found.append(RuleResult(R8, code, {"value": raw("weight")}))
    elif weight is not None and weight <= 0:
        found.append(RuleResult(R8, WEIGHT_NOT_POSITIVE, {"value": raw("weight")}))
    if values.get("comment") is INVALID:
        found.append(_comment_rule(raw("comment")))
    return found


def _comment_rule(cell: RawCell) -> RuleResult:
    """Why the comment has no canonical form: too long, control characters or not text."""
    if cell.kind in (CellKind.TEXT, CellKind.FORMULA):
        spec = FIELDS_BY_KEY["comment"]
        text = normalize_text(cell.value)
        if isinstance(text, str):
            if text_error(spec, text) == TOO_LONG:
                values = {"length": len(text), "max_length": spec.max_length}
                return RuleResult(R9, COMMENT_TOO_LONG, values)
            return RuleResult(R9, COMMENT_CONTROL_CHARACTER)
    return RuleResult(R9, COMMENT_NOT_TEXT, {"value": cell})

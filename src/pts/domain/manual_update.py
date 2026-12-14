"""The values of a manual update (PRD FR-28, FR-30). Pure.

The form's text becomes canonical values, which are checked with the value rules of a file
row (R1, R2, R5, R8, R9). Only fields that differ from the job's values are written.
"""

from collections.abc import Mapping
from decimal import Decimal, InvalidOperation

from pts.domain.cells import EMPTY_CELL, CellKind, RawCell
from pts.domain.comparison import Write, canonical_decimal
from pts.domain.fields import (
    FIELDS,
    INVALID,
    Field,
    FieldType,
    FileColumn,
    date_error,
    normalize_date,
    normalize_text,
    text_error,
)
from pts.domain.row_rules import RuleResult, value_rules

MANUAL_FIELDS: tuple[Field, ...] = tuple(
    spec for spec in FIELDS if spec.file_column is FileColumn.EDITABLE
)


def _value(spec: Field, text: str) -> tuple[object, RawCell]:
    """(canonical value or INVALID, the cell a rule message shows)."""
    stripped = text.strip()
    if not stripped:
        return None, EMPTY_CELL
    cell = RawCell(CellKind.TEXT, text)
    if spec.type is FieldType.DATE:
        value = normalize_date(stripped)
        if value is not INVALID and value is not None and date_error(value):
            value = INVALID
        return value, cell
    if spec.type is FieldType.DECIMAL:
        try:
            number = Decimal(stripped.replace(",", "."))
        except InvalidOperation:
            number = None
        # The bound holds every number an imported cell can hold, and stops «1e999999».
        if number is None or not number.is_finite() or abs(number.adjusted()) > 400:
            return INVALID, RawCell(CellKind.ERROR, stripped)
        return canonical_decimal(number), RawCell(CellKind.NUMBER, number)
    if spec.type is FieldType.YES_NO:
        return {"ja": True, "nei": False}.get(stripped.casefold(), INVALID), cell
    if spec.type is FieldType.CHOICE:
        return (stripped if stripped in spec.choices else INVALID), cell
    value = normalize_text(text)
    if isinstance(value, str) and text_error(spec, value):
        value = INVALID
    return value, cell


def plan_update(
    form: Mapping[str, str], current: Mapping[str, object]
) -> tuple[list[Write], list[RuleResult]]:
    """(what to write, the broken rules). With a broken rule nothing is written. A field
    the form does not send keeps its value; an empty *Stoppet* is Nei, as in a file."""
    values, cells = {}, {}
    for spec in MANUAL_FIELDS:
        if spec.key not in form:
            values[spec.key], cells[spec.key] = current.get(spec.key), EMPTY_CELL
        else:
            values[spec.key], cells[spec.key] = _value(spec, form[spec.key])
    if values["stopped"] is None:
        values["stopped"] = False
    if values["stopped"] is False:  # FR-30
        values["stop_reason"] = None
    problems = value_rules(cells, values)
    if problems:
        return [], problems
    writes = [
        Write(spec.key, current.get(spec.key), values[spec.key])
        for spec in MANUAL_FIELDS
        if values[spec.key] != current.get(spec.key)
    ]
    return writes, []

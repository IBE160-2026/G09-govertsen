"""Job rules that need no database (AD-1). Invalid user data gives a result, not an exception."""

from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import date

from pts.domain.fields import (
    FIELDS,
    INVALID,
    FieldType,
    Invalid,
    date_error,
    normalize_date,
    normalize_text,
    text_error,
)

# Field error codes. Norwegian texts for them live in the web layer (AD-8).
REQUIRED = "required"
INVALID_DATE = "invalid_date"
UNKNOWN_SUPPLIER = "unknown_supplier"
INVALID_VALUE = "invalid_value"

# The fields the planner fills in to create a job (PRD FR-1), in registry order.
NEW_JOB_KEYS = ("room", "area", "drawing_number", "revision", "supplier", "due_date")
NEW_JOB_FIELDS = tuple(f for f in FIELDS if f.key in NEW_JOB_KEYS)
# The fields the planner can edit later (PRD FR-2); the revision has its own use case.
EDIT_JOB_FIELDS = tuple(f for f in NEW_JOB_FIELDS if f.key != "revision")


@dataclass(frozen=True)
class NewJob:
    room: str
    area: str | None
    drawing_number: str
    revision: str
    supplier_id: int
    due_date: date


@dataclass(frozen=True)
class NewJobResult:
    job: NewJob | None
    errors: dict[str, str] = field(default_factory=dict)  # field key -> error code

    @property
    def ok(self) -> bool:
        return not self.errors


def format_job_id(number: int) -> str:
    return f"PTS-{number:04d}"


def is_open(delivered_date: date | None, closed_by_hand: bool) -> bool:
    """A job is open until it is delivered or closed by hand (AD-15). The one definition."""
    return delivered_date is None and not closed_by_hand


def _supplier_id(raw: object, supplier_ids: Collection[int]) -> int | None | Invalid:
    """The id of a known supplier, None when empty, or INVALID."""
    text = normalize_text(raw)
    if text is None:
        return None
    # Over 18 digits cannot be a supplier id, and int() refuses very long digit strings.
    if text is INVALID or not text.isascii() or not text.isdigit() or len(text) > 18:
        return INVALID
    number = int(text)
    return number if number in supplier_ids else INVALID


def _check_fields(
    raw: Mapping[str, object], supplier_ids: Collection[int], fields: tuple
) -> tuple[dict[str, object], dict[str, str]]:
    """The normalized values of `fields` and the error code of each invalid one."""
    values: dict[str, object] = {}
    errors: dict[str, str] = {}
    for spec in fields:
        value = raw.get(spec.key)
        if spec.type is FieldType.DATE:
            value = normalize_date(value)
            if value is INVALID:
                errors[spec.key] = INVALID_DATE
                continue
            if value is not None and (error := date_error(value)):
                errors[spec.key] = error
                continue
        elif spec.type is FieldType.SUPPLIER:
            value = _supplier_id(value, supplier_ids)
            if value is INVALID:
                errors[spec.key] = UNKNOWN_SUPPLIER
                continue
        else:
            value = normalize_text(value)
            if value is INVALID:  # not text at all; never treated as empty (AD-6)
                errors[spec.key] = INVALID_VALUE
                continue
            if value is not None and (error := text_error(spec, value)):
                errors[spec.key] = error
                continue
        if value is None and spec.required:
            errors[spec.key] = REQUIRED
            continue
        values[spec.key] = value
    return values, errors


def validate_new_job(raw: Mapping[str, object], supplier_ids: Collection[int]) -> NewJobResult:
    """Check and normalize the new-job form (PRD FR-1). `supplier_ids` are the known suppliers."""
    values, errors = _check_fields(raw, supplier_ids, NEW_JOB_FIELDS)
    if errors:
        return NewJobResult(None, errors)
    return NewJobResult(
        NewJob(
            room=values["room"],
            area=values["area"],
            drawing_number=values["drawing_number"],
            revision=values["revision"],
            supplier_id=values["supplier"],
            due_date=values["due_date"],
        )
    )


def validate_job_edit(
    raw: Mapping[str, object], supplier_ids: Collection[int]
) -> tuple[dict[str, object], dict[str, str]]:
    """Check the edit form with the rules of a new job (PRD FR-2): (values, errors), with
    the supplier's id under `supplier`."""
    return _check_fields(raw, supplier_ids, EDIT_JOB_FIELDS)


FUTURE_DATE = "future_date"


def validate_delivery_date(raw: object, today: date) -> tuple[date | None, str | None]:
    """The delivered date (PRD FR-29a): (date, None), or (None, error code). It is required
    and cannot be after `today`."""
    value = normalize_date(raw)
    if value is INVALID:
        return None, INVALID_DATE
    if value is None:
        return None, REQUIRED
    if error := date_error(value):
        return None, error
    if value > today:
        return None, FUTURE_DATE
    return value, None

"""The raw cell of a supplier file (AD-13): what the file held, typed and lossless.

The domain evaluates raw cells (Story 3.3), so they are plain values with no Excel types.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from enum import StrEnum


class CellKind(StrEnum):
    EMPTY = "empty"
    TEXT = "text"  # value: str, as in the file, not stripped
    NUMBER = "number"  # value: Decimal, never a float
    DATE = "date"  # value: the date, datetime, time or timedelta the file held
    BOOL = "bool"  # value: bool
    FORMULA = "formula"  # value: the formula text, starting with «=»; never evaluated
    ERROR = "error"  # value: the error text, e.g. «#DIV/0!»


@dataclass(frozen=True)
class RawCell:
    kind: CellKind
    value: object = None


EMPTY_CELL = RawCell(CellKind.EMPTY)


def is_blank(cell: RawCell) -> bool:
    """An empty cell, or text of only whitespace. A fully blank row is ignored (AD-10)."""
    if cell.kind is CellKind.EMPTY:
        return True
    return cell.kind is CellKind.TEXT and not str(cell.value).strip()


# The text form of a raw cell (AD-13): its kind is stored beside it, and `raw_to_text`
# gives the value as text that `raw_from_text` turns back into the same value. A date
# cell's text names which of the four values it holds, so nothing is lost.
_DATETIME, _DATE, _TIME, _TIMEDELTA = "datetime:", "date:", "time:", "timedelta:"


def raw_to_text(cell: RawCell) -> str | None:
    """The value of `cell` as text; None for an empty cell.

    Text, formula and error cells keep their text exactly. A number is the Decimal's own
    text, so its digits and exponent are kept. A bool is «true» or «false». A date cell is
    prefixed with its value type: «date:2026-11-23», «datetime:2026-11-23T08:30:00»,
    «time:08:30:00», or «timedelta:<days>,<seconds>,<microseconds>».
    """
    kind, value = cell.kind, cell.value
    if kind is CellKind.EMPTY:
        return None
    if kind is CellKind.NUMBER:
        return str(value)
    if kind is CellKind.BOOL:
        return "true" if value else "false"
    if kind is CellKind.DATE:
        if isinstance(value, datetime):  # before date: a datetime is a date
            return _DATETIME + value.isoformat()
        if isinstance(value, date):
            return _DATE + value.isoformat()
        if isinstance(value, time):
            return _TIME + value.isoformat()
        if isinstance(value, timedelta):
            return f"{_TIMEDELTA}{value.days},{value.seconds},{value.microseconds}"
        raise ValueError(f"not a date cell value: {value!r}")
    return str(value)


def raw_from_text(kind: CellKind | str, text: str | None) -> RawCell:
    """The raw cell that `raw_to_text` gave `text` for. Raises ValueError on other text."""
    kind = CellKind(kind)
    if kind is CellKind.EMPTY:
        if text is not None:
            raise ValueError(f"an empty cell has no value: {text!r}")
        return EMPTY_CELL
    if text is None:
        raise ValueError(f"a {kind} cell needs a value")
    if kind is CellKind.NUMBER:
        try:
            return RawCell(kind, Decimal(text))
        except InvalidOperation:
            raise ValueError(f"not a number: {text!r}") from None
    if kind is CellKind.BOOL:
        if text not in ("true", "false"):
            raise ValueError(f"not a bool: {text!r}")
        return RawCell(kind, text == "true")
    if kind is CellKind.DATE:
        return RawCell(kind, _date_value(text))
    return RawCell(kind, text)


def _date_value(text: str) -> date | datetime | time | timedelta:
    if text.startswith(_DATETIME):
        return datetime.fromisoformat(text.removeprefix(_DATETIME))
    if text.startswith(_DATE):
        return date.fromisoformat(text.removeprefix(_DATE))
    if text.startswith(_TIME):
        return time.fromisoformat(text.removeprefix(_TIME))
    if text.startswith(_TIMEDELTA):
        days, seconds, microseconds = (
            int(part) for part in text.removeprefix(_TIMEDELTA).split(",")
        )
        return timedelta(days=days, seconds=seconds, microseconds=microseconds)
    raise ValueError(f"not a date cell text: {text!r}")

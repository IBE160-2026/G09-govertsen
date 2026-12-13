"""The raw cell of a supplier file (AD-13): what the file held, typed and lossless.

The domain evaluates raw cells (Story 3.3), so they are plain values with no Excel types.
"""

from dataclasses import dataclass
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

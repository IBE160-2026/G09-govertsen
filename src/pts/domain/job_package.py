"""Which jobs a job package would create (PRD FR-31). Pure.

A row is checked with the rules of a new job (FR-1); a row that fails is skipped. A drawing
number that already exists, in PTS or earlier in the file, is only warned about.
"""

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, time

from pts.domain.cells import CellKind, RawCell
from pts.domain.jobs import NewJob, validate_new_job


@dataclass(frozen=True)
class PackageRow:
    row_number: int
    raw: Mapping[str, RawCell]
    job: NewJob | None  # None when the row is skipped
    errors: Mapping[str, str]  # field key -> error code, for a skipped row
    existing: int = 0  # jobs in PTS with this drawing number
    earlier_rows: tuple[int, ...] = ()  # rows above, to be created, with the same number


def drawing_key(number: str) -> str:
    """Drawing numbers are compared ignoring case."""
    return number.casefold()


def cell_value(cell: RawCell) -> object:
    """A file cell as the value the new-job rules check. A formula, an error or a yes/no
    value is left as something no field accepts."""
    if cell.kind is CellKind.EMPTY:
        return None
    if cell.kind is CellKind.TEXT:
        return cell.value
    if cell.kind is CellKind.NUMBER:
        return format(cell.value, "f")
    if cell.kind is CellKind.DATE:
        value = cell.value
        if isinstance(value, datetime) and value.time() == time(0, 0):
            return value.date()
        return value
    return False


def plan_package(
    rows: Iterable[tuple[int, Mapping[str, RawCell]]],
    supplier_id: int,
    existing_drawing_numbers: Sequence[str],
) -> tuple[PackageRow, ...]:
    existing = Counter(drawing_key(number) for number in existing_drawing_numbers)
    seen: dict[str, list[int]] = {}
    planned = []
    for row_number, raw in rows:
        data = {key: cell_value(cell) for key, cell in raw.items()} | {"supplier": str(supplier_id)}
        result = validate_new_job(data, {supplier_id})
        if not result.ok:
            planned.append(PackageRow(row_number, raw, None, result.errors))
            continue
        key = drawing_key(result.job.drawing_number)
        earlier = seen.setdefault(key, [])
        planned.append(PackageRow(row_number, raw, result.job, {}, existing[key], tuple(earlier)))
        earlier.append(row_number)
    return tuple(planned)

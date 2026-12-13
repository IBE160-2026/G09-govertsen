"""The supplier file (PRD FR-7): sheet «Jobber» with the registry's columns and labels.

Supplier-file texts come from the field registry and this module (AD-8).
"""

from collections.abc import Mapping, Sequence

from pts.domain.fields import CHOICE_LABELS, FILE_FIELDS, YES_NO_LABELS, Field, FieldType
from pts.excel.writer import write_sheet

SHEET_NAME = "Jobber"


def cell_value(spec: Field, value: object) -> object:
    """A canonical value as the cell the supplier sees: yes/no and choices in Norwegian."""
    if value is None:
        return None
    if spec.type is FieldType.YES_NO:
        return YES_NO_LABELS[value]
    if spec.type is FieldType.CHOICE:
        return CHOICE_LABELS[spec.key][value]
    return value


def supplier_file(rows: Sequence[Mapping[str, object]]) -> bytes:
    """The `.xlsx` bytes for export rows of canonical values keyed by registry key."""
    headers = [spec.label for spec in FILE_FIELDS]
    cells = ([cell_value(spec, row[spec.key]) for spec in FILE_FIELDS] for row in rows)
    return write_sheet(SHEET_NAME, headers, cells)

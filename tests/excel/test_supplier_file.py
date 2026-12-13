"""FR-7, AD-8: stored values become the Norwegian cells the supplier sees."""

from datetime import date
from decimal import Decimal

import pytest

from pts.domain.fields import FILE_FIELDS
from pts.excel.supplier_file import cell_value

SPECS = {spec.key: spec for spec in FILE_FIELDS}


@pytest.mark.parametrize(
    ("key", "value", "cell"),
    [
        ("stopped", True, "Ja"),
        ("stopped", False, "Nei"),
        ("stop_reason", "drawing_issue", "Tegningsfeil"),
        ("stop_reason", "missing_material", "Mangler materiale"),
        ("stop_reason", "check_requested", "Ønsker kontroll"),
        ("stop_reason", "other", "Annet"),
        ("stop_reason", None, None),
        ("material", date(2026, 11, 18), date(2026, 11, 18)),
        ("weight", Decimal("42.5"), Decimal("42.5")),
        ("comment", "=SUM(A1)", "=SUM(A1)"),
        ("room", "0101", "0101"),
        ("revision_note", None, None),
    ],
)
def test_cell_value_maps_stored_values_to_file_cells(key, value, cell):
    assert cell_value(SPECS[key], value) == cell

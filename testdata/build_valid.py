"""Build `testdata/valid.xlsx` from the seed through the production code (PRD FR-27a, AD-16).

The seed is loaded into a temporary data folder with `reset_database`, exactly as
`uv run pts-reset` does. Alfa's latest seeded export file, written by the production
writer, then gets the supplier updates in `UPDATES`, as a supplier would fill them in.
Run from the repository root:

    uv run python testdata/build_valid.py

A test builds the file again and compares it with the committed one (see README.md).
"""

import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

from pts.domain.fields import FILE_FIELDS, FileColumn
from pts.excel import texts
from pts.excel.writer import set_cell
from pts.services.seed import ALFA_LATEST_EXPORT, DEMO_TODAY, reset_database
from pts.settings import Settings

VALID_FILE = Path(__file__).with_name("valid.xlsx")

# Correct supplier updates by Job ID and registry key, as the cells the supplier types.
# Stage dates follow the stage order and lie after the export and not after DEMO_TODAY
# (27.11.2026); no expected delivery date is after the due date.
UPDATES: dict[str, dict[str, object]] = {
    "PTS-0001": {"inspected": date(2026, 11, 23)},
    "PTS-0002": {"welded": date(2026, 11, 24), "weight": Decimal("64.5")},
    "PTS-0003": {
        "material": date(2026, 11, 21),
        "expected_delivery_date": date(2026, 12, 16),
    },
    "PTS-0004": {
        "painted": date(2026, 11, 25),
        "comment": "Klar for sluttkontroll i uke 49.",
    },
}


def apply_updates(sheet, updates: dict[str, dict[str, object]]) -> None:
    """Write `updates` into the rows of sheet «Jobber», found by Jobb-ID and column label."""
    labels = {spec.key: spec.label for spec in FILE_FIELDS}
    editable = {spec.key for spec in FILE_FIELDS if spec.file_column is FileColumn.EDITABLE}
    columns = {cell.value: cell.column for cell in sheet[1]}
    rows = {
        sheet.cell(row=row, column=columns[labels["job_id"]]).value: row
        for row in range(2, sheet.max_row + 1)
    }
    for job_id, values in updates.items():
        if job_id not in rows:
            raise ValueError(f"{job_id} is not in the export file")
        for key, value in values.items():
            if key not in editable:
                raise ValueError(f"{key} is not a column the supplier fills in")
            set_cell(sheet.cell(row=rows[job_id], column=columns[labels[key]]), value)


def build_valid(target: Path) -> None:
    """Write the example file to `target`."""
    with tempfile.TemporaryDirectory() as work:
        settings = Settings(data_dir=Path(work) / "data", demo_today=DEMO_TODAY)
        reset_database(settings)
        workbook = load_workbook(settings.export_dir / f"{ALFA_LATEST_EXPORT.export_id}.xlsx")
        apply_updates(workbook[texts.JOBS_SHEET], UPDATES)
        workbook.save(target)


if __name__ == "__main__":
    build_valid(VALID_FILE)
    print(f"Wrote {VALID_FILE}")

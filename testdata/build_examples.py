"""Build the example files in `testdata/` from the seed through the production code
(PRD FR-27a, AD-16).

The seed is loaded into a temporary data folder with `reset_database`, exactly as
`uv run pts-reset` does. Every file starts from a seeded export file, written by the
production writer. These start from Alfa's latest export:

- `valid.xlsx`: the supplier updates in `UPDATES`, as a supplier would fill them in.
- `not-xlsx.csv`: the export's header and rows as semicolon-separated text (F1).
- `wrong-template.xlsx`: column «Sveiset» renamed to `RENAMED_LABEL`, every Export ID
  cell cleared (F2 and F3).
- `empty.xlsx`: every job row deleted, only the header left (F4).

These start from another seeded export, each with one supplier update:

- `older-export.xlsx`: Alfa's first export, which is not her latest (F5), with
  `OLDER_UPDATES`.
- `reused-export.xlsx`: Beta's export, with `REUSED_UPDATES`. It is accepted after a plain
  reset; F5 only when an approved import of that export exists (set up in the tests).

Run from the repository root:

    uv run python testdata/build_examples.py

The `.xlsx` files are saved with fixed timestamps, so building again changes no byte. A
test builds the files again and compares them with the committed ones (see README.md).
"""

import csv
import io
import tempfile
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from openpyxl import Workbook, load_workbook
from openpyxl.writer.excel import ExcelWriter

from pts.domain.fields import EXPORT_ID_FIELD, FILE_FIELDS, FileColumn
from pts.excel import texts
from pts.excel.writer import set_cell
from pts.services.seed import (
    ALFA_FIRST_EXPORT,
    ALFA_LATEST_EXPORT,
    BETA_EXPORT,
    DEMO_TODAY,
    EXPORT_TIME,
    DemoExport,
    reset_database,
)
from pts.settings import Settings

TESTDATA = Path(__file__).parent
VALID = "valid.xlsx"
NOT_XLSX = "not-xlsx.csv"
WRONG_TEMPLATE = "wrong-template.xlsx"
EMPTY = "empty.xlsx"
OLDER_EXPORT = "older-export.xlsx"
REUSED_EXPORT = "reused-export.xlsx"
EXAMPLES = (VALID, NOT_XLSX, WRONG_TEMPLATE, EMPTY, OLDER_EXPORT, REUSED_EXPORT)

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

# `older-export.xlsx` and `reused-export.xlsx`: one correct supplier update each, after the
# export date and not after DEMO_TODAY, so only F5 can reject the file.
OLDER_UPDATES: dict[str, dict[str, object]] = {"PTS-0002": {"welded": date(2026, 11, 10)}}
REUSED_UPDATES: dict[str, dict[str, object]] = {"PTS-0007": {"inspected": date(2026, 11, 18)}}

# The seeded export each file is made from.
SOURCES: dict[str, DemoExport] = {
    VALID: ALFA_LATEST_EXPORT,
    NOT_XLSX: ALFA_LATEST_EXPORT,
    WRONG_TEMPLATE: ALFA_LATEST_EXPORT,
    EMPTY: ALFA_LATEST_EXPORT,
    OLDER_EXPORT: ALFA_FIRST_EXPORT,
    REUSED_EXPORT: BETA_EXPORT,
}

# `wrong-template.xlsx`: the column renamed, as a supplier might retype its header.
RENAMED_KEY = "welded"
RENAMED_LABEL = "Sveist"

# The time stored in every example `.xlsx`: when Alfa's latest export was made. One fixed
# time for all files, so rebuilding them changes no byte.
FILE_TIME = datetime.combine(ALFA_LATEST_EXPORT.export_date, EXPORT_TIME)
CSV_DELIMITER = ";"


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


def _column(sheet, key: str) -> int:
    label = next(spec.label for spec in FILE_FIELDS if spec.key == key)
    return next(cell.column for cell in sheet[1] if cell.value == label)


def break_template(sheet) -> None:
    """Rename column «Sveiset» and clear every Export ID cell."""
    set_cell(sheet.cell(row=1, column=_column(sheet, RENAMED_KEY)), RENAMED_LABEL)
    export_id_column = _column(sheet, EXPORT_ID_FIELD.key)
    for row in range(2, sheet.max_row + 1):
        sheet.cell(row=row, column=export_id_column).value = None


def delete_job_rows(sheet) -> None:
    """Delete every row below the header."""
    if sheet.max_row > 1:
        sheet.delete_rows(2, sheet.max_row - 1)


def csv_text(sheet) -> str:
    """The sheet's rows as semicolon-separated text, values as the supplier sees them."""
    stream = io.StringIO()
    writer = csv.writer(stream, delimiter=CSV_DELIMITER, lineterminator="\n")
    for row in sheet.iter_rows(values_only=True):
        writer.writerow([_shown(value) for value in row])
    return stream.getvalue()


def _shown(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime | date):
        return f"{value:%d.%m.%Y}"
    if isinstance(value, float):
        return str(Decimal(repr(value))).replace(".", ",")
    return str(value)


def save_fixed(workbook: Workbook, target: Path) -> None:
    """Save `workbook` with FILE_TIME as its document and zip times, so rebuilding it
    gives the same bytes."""
    workbook.properties.created = FILE_TIME
    workbook.properties.modified = FILE_TIME
    saved = io.BytesIO()
    ExcelWriter(workbook, ZipFile(saved, "w", ZIP_DEFLATED, allowZip64=False)).save()
    with ZipFile(saved) as source, ZipFile(target, "w", ZIP_DEFLATED) as copy:
        for member in source.infolist():
            fixed = ZipInfo(member.filename, date_time=FILE_TIME.timetuple()[:6])
            fixed.compress_type = ZIP_DEFLATED
            copy.writestr(fixed, source.read(member))


def build_examples(folder: Path) -> None:
    """Write every example file to `folder`."""
    with tempfile.TemporaryDirectory() as work:
        settings = Settings(data_dir=Path(work) / "data", demo_today=DEMO_TODAY)
        reset_database(settings)

        def export_file(demo: DemoExport = ALFA_LATEST_EXPORT) -> Workbook:
            return load_workbook(settings.export_dir / f"{demo.export_id}.xlsx")

        valid = export_file()
        apply_updates(valid[texts.JOBS_SHEET], UPDATES)
        save_fixed(valid, folder / VALID)

        (folder / NOT_XLSX).write_text(
            csv_text(export_file()[texts.JOBS_SHEET]), encoding="utf-8", newline=""
        )

        wrong = export_file()
        break_template(wrong[texts.JOBS_SHEET])
        save_fixed(wrong, folder / WRONG_TEMPLATE)

        empty = export_file()
        delete_job_rows(empty[texts.JOBS_SHEET])
        save_fixed(empty, folder / EMPTY)

        for name, updates in ((OLDER_EXPORT, OLDER_UPDATES), (REUSED_EXPORT, REUSED_UPDATES)):
            workbook = export_file(SOURCES[name])
            apply_updates(workbook[texts.JOBS_SHEET], updates)
            save_fixed(workbook, folder / name)


if __name__ == "__main__":
    build_examples(TESTDATA)
    for name in EXAMPLES:
        print(f"Wrote {TESTDATA / name}")

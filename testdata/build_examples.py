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

These start from Alfa's latest export and are accepted as files, but have rows that are
rejected:

- `invalid-stopped.xlsx` (R1, R2), `invalid-date.xlsx` (R5), `invalid-weight.xlsx` (R8)
  and `invalid-comment.xlsx` (R9): the values in `INVALID_UPDATES`.
- `unknown-job.xlsx`: one Jobb-ID replaced with one that does not exist (R6).
- `duplicate-job-id.xlsx`: one job row written over the next (R7).

These are accepted as files and have rows with warnings:

- `revision-mismatch.xlsx`: Beta's export as it is; one job got a new revision after it (W8).
- `locked-field-changed.xlsx`: Alfa's latest export with the locked cells in
  `LOCKED_CHANGES` changed (W10).
- `delay.xlsx`: Alfa's latest export with the late date in `DELAY_UPDATES` (W11).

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
from pts.domain.file_checks import MAX_JOB_ROWS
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
PACKAGE_SOURCE = (
    TESTDATA.parent
    / ".docs/planning-artifacts/prds/prd-PTS-2026-11-08/pts-job-package-template.xlsx"
)
PACKAGE_TEMPLATE = "job-package-template.xlsx"
JOB_PACKAGE = "job-package.xlsx"
# Rom, Område, Tegningsnummer, Revisjon, Frist. Row 4 has no drawing number, and row 5 has
# the drawing number of the seeded job PTS-0001.
PACKAGE_ROWS = (
    ("0101", "Område A", "DEMO-5001", "A", datetime(2026, 12, 18)),
    ("0102", "Område A", "DEMO-5002", "B", datetime(2026, 12, 18)),
    ("0205", "Område B", None, "A", datetime(2026, 12, 18)),
    ("0310", None, "DEMO-1001", "A", datetime(2027, 1, 8)),
)
VALID = "valid.xlsx"
NOT_XLSX = "not-xlsx.csv"
WRONG_TEMPLATE = "wrong-template.xlsx"
EMPTY = "empty.xlsx"
OLDER_EXPORT = "older-export.xlsx"
REUSED_EXPORT = "reused-export.xlsx"
INVALID_STOPPED = "invalid-stopped.xlsx"
INVALID_DATE = "invalid-date.xlsx"
INVALID_WEIGHT = "invalid-weight.xlsx"
INVALID_COMMENT = "invalid-comment.xlsx"
UNKNOWN_JOB = "unknown-job.xlsx"
DUPLICATE_JOB_ID = "duplicate-job-id.xlsx"
EXAMPLES = (
    VALID,
    NOT_XLSX,
    WRONG_TEMPLATE,
    EMPTY,
    OLDER_EXPORT,
    REUSED_EXPORT,
    INVALID_STOPPED,
    INVALID_DATE,
    INVALID_WEIGHT,
    INVALID_COMMENT,
    UNKNOWN_JOB,
    DUPLICATE_JOB_ID,
    "revision-mismatch.xlsx",
    "locked-field-changed.xlsx",
    "delay.xlsx",
)
REVISION_MISMATCH, LOCKED_CHANGED, DELAY = EXAMPLES[-3:]
EXAMPLES += ("stage-out-of-order.xlsx", "missing-job.xlsx", "outdated-export.xlsx")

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

# The cells of the files that test the value rules, by Job ID and registry key. Values
# the supplier could type or paste; the other cells are as exported.
INVALID_UPDATES: dict[str, dict[str, dict[str, object]]] = {
    INVALID_STOPPED: {
        "PTS-0001": {"stopped": "Kanskje"},  # R1
        "PTS-0002": {"stopped": "Ja"},  # R2: no stop reason
    },
    INVALID_DATE: {
        "PTS-0001": {"inspected": "neste uke"},  # R5
        "PTS-0002": {"welded": "24.11.2026"},  # a date as text is accepted
    },
    INVALID_WEIGHT: {
        "PTS-0002": {"weight": "64,5"},  # R8: a number stored as text
        "PTS-0003": {"weight": 0},  # R8
        "PTS-0004": {"weight": -5},  # R8
        "PTS-0006": {"weight": Decimal("42.5")},
    },
    INVALID_COMMENT: {
        "PTS-0001": {"comment": ("Avvik på sveis. " * 63).strip()},  # R9: 1007 characters
        "PTS-0002": {"comment": "Sveising starter i uke 48."},
    },
}

# `unknown-job.xlsx`: this job's row gets a Job ID that does not exist.
REPLACED_JOB, MISSING_JOB = "PTS-0006", "PTS-9999"
# `duplicate-job-id.xlsx`: the first job's row is written over the second.
COPIED_JOB, OVERWRITTEN_JOB = "PTS-0005", "PTS-0006"

# `locked-field-changed.xlsx`: a supplier moves the due date and changes the room.
LOCKED_CHANGES: dict[str, dict[str, object]] = {
    "PTS-0001": {"room": "0102", "due_date": date(2026, 12, 18)},
}
# `delay.xlsx`: an expected delivery after the job's due date (18.12.2026).
DELAY_UPDATES: dict[str, dict[str, object]] = {
    "PTS-0003": {"expected_delivery_date": date(2026, 12, 22)},
}

# `stage-out-of-order.xlsx`: the four W12 cases, one per job.
STAGE_UPDATES: dict[str, dict[str, object]] = {
    "PTS-0001": {"blasted": date(2026, 11, 25)},  # Kontrollert is missing
    "PTS-0003": {"welded": date(2026, 12, 1)},  # after the demo date
    "PTS-0004": {"blasted": None},  # a date is removed
    "PTS-0005": {"welded": date(2026, 11, 2)},  # before Material
}
# `missing-job.xlsx`: this open job's row is deleted.
OMITTED_JOB = "PTS-0005"
STAGE_ORDER, MISSING_ROW = "stage-out-of-order.xlsx", "missing-job.xlsx"

# `outdated-export.xlsx`: from Alfa's first export, which is older than the latest. PTS has
# changed some of these jobs since, so one value is in conflict (W9, W15).
OUTDATED = "outdated-export.xlsx"
OUTDATED_UPDATES: dict[str, dict[str, object]] = {
    "PTS-0001": {"inspected": date(2026, 11, 10)},  # applied
    "PTS-0004": {"inspected": date(2026, 11, 9)},  # PTS has 10.11: a conflict
}

# The seeded export each file is made from.
SOURCES: dict[str, DemoExport] = {
    VALID: ALFA_LATEST_EXPORT,
    NOT_XLSX: ALFA_LATEST_EXPORT,
    WRONG_TEMPLATE: ALFA_LATEST_EXPORT,
    EMPTY: ALFA_LATEST_EXPORT,
    OLDER_EXPORT: ALFA_FIRST_EXPORT,
    OUTDATED: ALFA_FIRST_EXPORT,
    REUSED_EXPORT: BETA_EXPORT,
    REVISION_MISMATCH: BETA_EXPORT,
    **dict.fromkeys((LOCKED_CHANGED, DELAY, STAGE_ORDER, MISSING_ROW), ALFA_LATEST_EXPORT),
    **dict.fromkeys((*INVALID_UPDATES, UNKNOWN_JOB, DUPLICATE_JOB_ID), ALFA_LATEST_EXPORT),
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
            cell = sheet.cell(row=rows[job_id], column=columns[labels[key]])
            if value is None:  # the supplier empties the cell
                cell.value = None
            else:
                set_cell(cell, value)


def _column(sheet, key: str) -> int:
    label = next(spec.label for spec in FILE_FIELDS if spec.key == key)
    return next(cell.column for cell in sheet[1] if cell.value == label)


def _row(sheet, job_id: str) -> int:
    column = _column(sheet, "job_id")
    return next(
        row for row in range(2, sheet.max_row + 1) if sheet.cell(row, column).value == job_id
    )


def replace_job_id(sheet) -> None:
    """Give the row of REPLACED_JOB a Job ID that PTS has never made."""
    set_cell(sheet.cell(_row(sheet, REPLACED_JOB), _column(sheet, "job_id")), MISSING_JOB)


def duplicate_job_row(sheet) -> None:
    """Write every value of COPIED_JOB's row over OVERWRITTEN_JOB's row."""
    source, target = _row(sheet, COPIED_JOB), _row(sheet, OVERWRITTEN_JOB)
    for column in range(1, sheet.max_column + 1):
        sheet.cell(target, column).value = sheet.cell(source, column).value


def change_locked_cells(sheet) -> None:
    """Write LOCKED_CHANGES into locked columns, which sheet protection would refuse."""
    for job_id, values in LOCKED_CHANGES.items():
        for key, value in values.items():
            set_cell(sheet.cell(_row(sheet, job_id), _column(sheet, key)), value)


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


def keep_as_text(sheet) -> None:
    """Every job row typed as text (dates as dates), so Excel keeps «0101» and «1-2»."""
    for row in range(2, MAX_JOB_ROWS + 2):
        for column in range(1, 6):
            sheet.cell(row=row, column=column).number_format = "DD.MM.YYYY" if column == 5 else "@"


def build_job_packages(folder: Path) -> None:
    """The job package template (PRD addendum A1.2) and the example package made from it."""
    template = load_workbook(PACKAGE_SOURCE)
    keep_as_text(template[texts.PACKAGE_SHEET])
    save_fixed(template, folder / PACKAGE_TEMPLATE)
    package = load_workbook(PACKAGE_SOURCE)
    sheet = package[texts.PACKAGE_SHEET]
    sheet.delete_rows(2, sheet.max_row - 1)
    for row, values in enumerate(PACKAGE_ROWS, start=2):
        for column, value in enumerate(values, start=1):
            cell = sheet.cell(row=row, column=column)
            cell.value = value
    keep_as_text(sheet)
    save_fixed(package, folder / JOB_PACKAGE)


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

        for name, updates in INVALID_UPDATES.items():
            workbook = export_file()
            apply_updates(workbook[texts.JOBS_SHEET], updates)
            save_fixed(workbook, folder / name)

        save_fixed(export_file(BETA_EXPORT), folder / REVISION_MISMATCH)

        locked = export_file()
        change_locked_cells(locked[texts.JOBS_SHEET])
        save_fixed(locked, folder / LOCKED_CHANGED)

        delayed = export_file()
        apply_updates(delayed[texts.JOBS_SHEET], DELAY_UPDATES)
        save_fixed(delayed, folder / DELAY)

        outdated = export_file(ALFA_FIRST_EXPORT)
        apply_updates(outdated[texts.JOBS_SHEET], OUTDATED_UPDATES)
        save_fixed(outdated, folder / OUTDATED)

        ordered = export_file()
        apply_updates(ordered[texts.JOBS_SHEET], STAGE_UPDATES)
        save_fixed(ordered, folder / STAGE_ORDER)

        missing = export_file()
        missing[texts.JOBS_SHEET].delete_rows(_row(missing[texts.JOBS_SHEET], OMITTED_JOB))
        save_fixed(missing, folder / MISSING_ROW)

        for name, change in ((UNKNOWN_JOB, replace_job_id), (DUPLICATE_JOB_ID, duplicate_job_row)):
            workbook = export_file()
            change(workbook[texts.JOBS_SHEET])
            save_fixed(workbook, folder / name)


if __name__ == "__main__":
    build_examples(TESTDATA)
    build_job_packages(TESTDATA)
    for name in EXAMPLES:
        print(f"Wrote {TESTDATA / name}")

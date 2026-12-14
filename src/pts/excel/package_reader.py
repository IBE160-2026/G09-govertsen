"""Read a job package safely (PRD FR-31; AD-1, AD-10), with the file checks of a supplier
file: size, macro content, template (sheet and columns), no rows and too many rows.
"""

from io import BytesIO
from zipfile import BadZipFile, ZipFile

from openpyxl import load_workbook

from pts.domain.cells import EMPTY_CELL, is_blank
from pts.domain.file_checks import (
    F1,
    F2,
    F4,
    MAX_FILE_BYTES,
    MAX_JOB_ROWS,
    MISSING_COLUMN,
    MISSING_SHEET,
    NO_JOB_ROWS,
    NOT_XLSX,
    TOO_BIG,
    TOO_MANY_ROWS,
    UNREADABLE,
    FileProblem,
)
from pts.excel import texts
from pts.excel.reader import FILE_SUFFIX, FileRow, _check_archive, _log_unreadable, raw_cell


def read_job_package(name: str, data: bytes) -> list[FileRow] | list[FileProblem]:
    """The rows of the job package `name`, or every problem that rejects the file."""
    if len(data) > MAX_FILE_BYTES:
        return [FileProblem(F1, TOO_BIG, {"limit_mb": MAX_FILE_BYTES // (1024 * 1024)})]
    try:
        with ZipFile(BytesIO(data)) as archive:
            problem = _check_archive(archive)
        if problem is not None:
            return [problem]
        if not name.lower().endswith(FILE_SUFFIX):
            return [FileProblem(F1, NOT_XLSX)]
        return _read_workbook(data)
    except BadZipFile:
        return [FileProblem(F1, NOT_XLSX)]
    except Exception:  # the zip, the XML or the workbook structure cannot be read
        _log_unreadable()
        return [FileProblem(F1, UNREADABLE)]


def _read_workbook(data: bytes) -> list[FileRow] | list[FileProblem]:
    workbook = load_workbook(
        BytesIO(data), read_only=True, keep_vba=False, keep_links=False, data_only=False
    )
    try:
        if texts.PACKAGE_SHEET not in workbook.sheetnames:
            return [FileProblem(F2, MISSING_SHEET, {"sheet": texts.PACKAGE_SHEET})]
        sheet = workbook[texts.PACKAGE_SHEET]
        sheet.reset_dimensions()  # a stated size is not trusted
        header = next(sheet.iter_rows(min_row=1, max_row=1), ())
        positions: dict[str, int] = {}
        for index, cell in enumerate(header):
            if isinstance(cell.value, str):
                positions.setdefault(cell.value.strip(), index)
        missing = [label for label in texts.PACKAGE_COLUMNS.values() if label not in positions]
        if missing:
            return [FileProblem(F2, MISSING_COLUMN, {"column": label}) for label in missing]
        columns = {key: positions[label] for key, label in texts.PACKAGE_COLUMNS.items()}
        rows: list[FileRow] = []
        width = max(columns.values()) + 1
        for number, cells in enumerate(sheet.iter_rows(min_row=2, max_col=width), start=2):
            raw = {
                key: raw_cell(cells[index]) if index < len(cells) else EMPTY_CELL
                for key, index in columns.items()
            }
            if all(is_blank(cell) for cell in raw.values()):
                continue
            if len(rows) == MAX_JOB_ROWS:
                return [FileProblem(F1, TOO_MANY_ROWS, {"limit": MAX_JOB_ROWS})]
            rows.append(FileRow(number, raw))
    finally:
        workbook.close()
    return rows or [FileProblem(F4, NO_JOB_ROWS)]

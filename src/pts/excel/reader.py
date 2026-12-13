"""Read a returned supplier file safely and run the file checks F1, F2, F4 and F3 (AD-1, AD-10).

The file is data only. Its size, its unpacked size and its macro content are checked on
the zip before any XML is parsed. openpyxl then reads it in read-only mode without macros,
without external links and without evaluating formulas; `defusedxml` guards the XML.
Columns of sheet «Jobber» are found by their header text (AD-6). Each job row's cells are
kept as typed raw cells keyed by registry key (AD-13), with the Excel row number.

The checks run in the order F1, F2, F4, F3. F1 stops at once. When F2 fails, a missing
Export ID (F3) is reported with it and checking stops. An unknown Export ID is the upload
service's check, because it needs the database.
"""

import logging
import math
from dataclasses import dataclass
from decimal import Decimal
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from openpyxl import load_workbook

from pts.domain.cells import EMPTY_CELL, CellKind, RawCell, is_blank
from pts.domain.fields import EXPORT_ID_FIELD, FILE_FIELDS
from pts.domain.file_checks import (
    DIFFERING_EXPORT_IDS,
    F1,
    F2,
    F3,
    F4,
    MACRO,
    MAX_FILE_BYTES,
    MAX_JOB_ROWS,
    MAX_UNCOMPRESSED_BYTES,
    MISSING_COLUMN,
    MISSING_EXPORT_ID,
    MISSING_SHEET,
    NO_JOB_ROWS,
    NOT_XLSX,
    TOO_BIG,
    TOO_BIG_UNCOMPRESSED,
    TOO_MANY_ROWS,
    UNREADABLE,
    FileProblem,
)
from pts.excel import texts

logger = logging.getLogger("pts")

FILE_SUFFIX = ".xlsx"
_MB = 1024 * 1024

# Macro content, whatever the file is called: a VBA project, an Excel 4 macro sheet, or a
# macro-enabled content type. Matched in lower case.
_MACRO_MEMBERS = ("vbaproject.bin", "/macrosheets/")
_MACRO_CONTENT_TYPES = (b"macroenabled", b"vbaproject", b"macrosheet")
_CONTENT_TYPES = "[Content_Types].xml"


@dataclass(frozen=True)
class FileRow:
    """One job row: its Excel row number and a raw cell for every file column."""

    row_number: int
    cells: dict[str, RawCell]


@dataclass(frozen=True)
class SupplierFileContent:
    """A file that passed F1, F2, F4 and the missing and differing Export ID checks."""

    export_id: str
    rows: tuple[FileRow, ...]


def read_supplier_file(name: str, data: bytes) -> SupplierFileContent | list[FileProblem]:
    """The job rows of the file `name` with content `data`, or every problem that rejects it."""
    if len(data) > MAX_FILE_BYTES:
        return [FileProblem(F1, TOO_BIG, {"limit_mb": MAX_FILE_BYTES // _MB})]
    try:
        archive = ZipFile(BytesIO(data))
    except BadZipFile:
        return [FileProblem(F1, NOT_XLSX)]
    except Exception:  # e.g. a damaged zip directory
        _log_unreadable()
        return [FileProblem(F1, UNREADABLE)]
    with archive:
        try:
            problem = _check_archive(archive)
        except Exception:
            _log_unreadable()
            problem = FileProblem(F1, UNREADABLE)
    if problem is not None:
        return [problem]
    if not name.lower().endswith(FILE_SUFFIX):
        return [FileProblem(F1, NOT_XLSX)]
    try:
        return _read_workbook(data)
    except Exception:  # the XML or the workbook structure cannot be read
        _log_unreadable()
        return [FileProblem(F1, UNREADABLE)]


def _log_unreadable() -> None:
    """Log why a file was F1 unreadable, so a PTS fault is not hidden. Never the content."""
    logger.warning("Uploaded file could not be read (F1)", exc_info=True)


def _check_archive(archive: ZipFile) -> FileProblem | None:
    """F1 on the zip itself: unpacked size and macro content. Parses no XML."""
    members = archive.infolist()
    # The zip reader never unpacks more than a member's stated size, so the sum is a bound.
    if sum(member.file_size for member in members) > MAX_UNCOMPRESSED_BYTES:
        return FileProblem(F1, TOO_BIG_UNCOMPRESSED, {"limit_mb": MAX_UNCOMPRESSED_BYTES // _MB})
    names = [member.filename.lower() for member in members]
    if any(part in name for name in names for part in _MACRO_MEMBERS):
        return FileProblem(F1, MACRO)
    if _CONTENT_TYPES in archive.namelist():
        content_types = archive.read(_CONTENT_TYPES).lower()
        if any(marker in content_types for marker in _MACRO_CONTENT_TYPES):
            return FileProblem(F1, MACRO)
    return None


def _read_workbook(data: bytes) -> SupplierFileContent | list[FileProblem]:
    workbook = load_workbook(
        BytesIO(data), read_only=True, keep_vba=False, keep_links=False, data_only=False
    )
    try:
        if texts.JOBS_SHEET not in workbook.sheetnames:
            return [FileProblem(F2, MISSING_SHEET, {"sheet": texts.JOBS_SHEET})]
        sheet = workbook[texts.JOBS_SHEET]
        sheet.reset_dimensions()  # a stated size is not trusted; rows are read as found
        columns = _find_columns(sheet)
        rows = _read_rows(sheet, columns)
    finally:
        workbook.close()
    if isinstance(rows, FileProblem):
        return [rows]
    return _check_rows(columns, rows)


def _find_columns(sheet) -> dict[str, int]:
    """Registry key -> 0-based column position, for the template columns found in row 1."""
    header = next(sheet.iter_rows(min_row=1, max_row=1), ())
    positions: dict[str, int] = {}
    for index, cell in enumerate(header):
        if isinstance(cell.value, str):
            positions.setdefault(cell.value.strip(), index)  # the first of equal headers
    return {
        spec.key: positions[spec.label.strip()]
        for spec in FILE_FIELDS
        if spec.label.strip() in positions
    }


def _read_rows(sheet, columns: dict[str, int]) -> list[FileRow] | FileProblem:
    """The job rows; a fully blank row is ignored. Stops at row MAX_JOB_ROWS + 1 (F1)."""
    if not columns:
        return []
    width = max(columns.values()) + 1
    rows: list[FileRow] = []
    for row_number, cells in enumerate(sheet.iter_rows(min_row=2, max_col=width), start=2):
        raw = {
            key: raw_cell(cells[index]) if index < len(cells) else EMPTY_CELL
            for key, index in columns.items()
        }
        if all(is_blank(cell) for cell in raw.values()):
            continue
        if len(rows) == MAX_JOB_ROWS:
            return FileProblem(F1, TOO_MANY_ROWS, {"limit": MAX_JOB_ROWS})
        rows.append(FileRow(row_number, raw))
    return rows


def raw_cell(cell) -> RawCell:
    """A read-only openpyxl cell as a raw cell. Lossless: text is not stripped, a float
    becomes the Decimal of its shortest repr, a date stays as openpyxl returns it, and a
    formula keeps its text and is never evaluated."""
    value, data_type = cell.value, cell.data_type
    if data_type == "f":
        text = value if isinstance(value, str) else getattr(value, "text", None)
        return RawCell(CellKind.FORMULA, text if text is not None else str(value))
    if value is None:
        return EMPTY_CELL
    if data_type == "e":
        return RawCell(CellKind.ERROR, str(value))
    if data_type == "b" or isinstance(value, bool):
        return RawCell(CellKind.BOOL, bool(value))
    if data_type == "d":
        return RawCell(CellKind.DATE, value)
    if isinstance(value, int):
        return RawCell(CellKind.NUMBER, Decimal(value))
    if isinstance(value, float):
        if not math.isfinite(value):  # e.g. «1E999»: no number Excel can hold
            return RawCell(CellKind.ERROR, repr(value))
        return RawCell(CellKind.NUMBER, Decimal(repr(value)))
    return RawCell(CellKind.TEXT, value if isinstance(value, str) else str(value))


def _export_id(cell: RawCell) -> str | None:
    """The Export ID a row names, as text; None when the cell is blank."""
    if is_blank(cell):
        return None
    if cell.kind is CellKind.TEXT:
        return str(cell.value).strip()
    if cell.kind is CellKind.NUMBER:
        return format(cell.value, "f")
    return str(cell.value)


def _check_rows(
    columns: dict[str, int], rows: list[FileRow]
) -> SupplierFileContent | list[FileProblem]:
    """F2 (with a missing Export ID), then F4, then F3: missing, then differing."""
    key = EXPORT_ID_FIELD.key
    missing = [spec for spec in FILE_FIELDS if spec.key not in columns]
    if missing:
        problems = [FileProblem(F2, MISSING_COLUMN, {"column": spec.label}) for spec in missing]
        if key not in columns or any(_export_id(row.cells[key]) is None for row in rows):
            problems.append(FileProblem(F3, MISSING_EXPORT_ID))
        return problems
    if not rows:
        return [FileProblem(F4, NO_JOB_ROWS)]
    ids = [_export_id(row.cells[key]) for row in rows]
    problems = []
    if None in ids:
        problems.append(FileProblem(F3, MISSING_EXPORT_ID))
    distinct = tuple(dict.fromkeys(export_id for export_id in ids if export_id is not None))
    if len(distinct) > 1:
        problems.append(FileProblem(F3, DIFFERING_EXPORT_IDS, {"export_ids": distinct}))
    if problems:
        return problems
    return SupplierFileContent(distinct[0], tuple(rows))

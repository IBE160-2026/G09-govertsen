"""The supplier file (PRD FR-7, FR-9): the fixed Norwegian template around sheet «Jobber».

Column order, labels, locked or editable and the allowed values come from the field
registry (AD-6); the other supplier-file texts come from `pts.excel.texts` (AD-8). The
styling never changes a stored cell value: the cells are written by `write_table`.
The in-file checks only guide the supplier; every rule is checked again on import.
"""

from collections.abc import Mapping, Sequence
from datetime import date
from itertools import pairwise

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.utils import get_column_letter, quote_sheetname
from openpyxl.workbook.protection import WorkbookProtection
from openpyxl.worksheet.datavalidation import DataValidation

from pts.domain.fields import (
    CHOICE_LABELS,
    FIELDS_BY_KEY,
    FILE_FIELDS,
    MAX_DATE,
    MIN_DATE,
    NEW_REVISION_NOTE,
    STAGE_KEYS,
    STOP_REASONS,
    YES_NO_LABELS,
    Field,
    FieldType,
    FileColumn,
)
from pts.excel import texts
from pts.excel.writer import DATE_FORMAT, set_cell, workbook_bytes, write_table

SHEET_NAME = texts.JOBS_SHEET

# Colours of the template draft (PRD folder, `make_template.py`).
HEADER_LOCKED_FILL = PatternFill("solid", fgColor="595959")
HEADER_EDITABLE_FILL = PatternFill("solid", fgColor="1F4E78")
LOCKED_FILL = PatternFill("solid", fgColor="E7E6E6")  # grey
EDITABLE_FILL = PatternFill("solid", fgColor="FFF2CC")  # yellow
# Conditional fills set both colours: Excel reads a solid conditional fill from bgColor.
MISSING_FILL = PatternFill("solid", start_color="FFC7CE", end_color="FFC7CE")  # red: missing
OUT_OF_ORDER_FILL = PatternFill("solid", start_color="FFD966", end_color="FFD966")  # orange
# A job with a new revision (FR-10): Revisjon and Revisjonsmerknad stand out, still locked.
NEW_REVISION_FILL = PatternFill("solid", fgColor="F8CBAD")  # light red
NEW_REVISION_FONT = Font(bold=True, color="9C0006")  # dark red
NEW_REVISION_KEYS = ("revision", "revision_note")
_SIDE = Side(style="thin", color="BFBFBF")
BORDER = Border(left=_SIDE, right=_SIDE, top=_SIDE, bottom=_SIDE)
HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_HEIGHT = 42
TEXT_FORMAT = "@"  # text cells stay text, e.g. room «0101» keeps its leading zero

# Column widths of the draft, keyed by registry key; other columns get DEFAULT_WIDTH.
WIDTHS = {
    "export_id": 18,
    "export_date": 12,
    "job_id": 10,
    "room": 8,
    "drawing_number": 28,
    "revision": 10,
    "revision_note": 16,
    "supplier": 26,
    "due_date": 12,
    "weight": 10,
    "stopped": 10,
    "stop_reason": 18,
    "comment": 40,
}
DEFAULT_WIDTH = 13
INSTRUCTIONS_WIDTH = 110

# The header row and the columns up to and including this one stay visible.
LAST_FROZEN_KEY = "drawing_number"

COLUMNS = {spec.key: get_column_letter(index) for index, spec in enumerate(FILE_FIELDS, 1)}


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
    """The `.xlsx` bytes for export rows of canonical values keyed by registry key.

    Sheets: «Instruksjoner» (shown when opened), «Jobber» and «Lister» (very hidden), all
    protected without a password.
    """
    workbook = Workbook()
    jobs = workbook.active
    jobs.title = texts.JOBS_SHEET
    headers = [spec.label for spec in FILE_FIELDS]
    cells = ([cell_value(spec, row[spec.key]) for spec in FILE_FIELDS] for row in rows)
    last_row = 1 + write_table(jobs, headers, cells)

    lists = _write_lists(workbook)
    _style_jobs(jobs, last_row)
    _mark_new_revisions(jobs, rows)
    if last_row > 1:
        _add_validation(jobs, lists, last_row)
        _add_highlighting(jobs, last_row)
    _protect(jobs)
    _write_instructions(workbook, rows[0] if rows else None)

    workbook.active = 0  # «Instruksjoner»
    workbook.security = WorkbookProtection(lockStructure=True)  # no password
    jobs.sheet_view.tabSelected = False
    return workbook_bytes(workbook)


def _style_jobs(sheet, last_row: int) -> None:
    for index, spec in enumerate(FILE_FIELDS, start=1):
        locked = spec.file_column is FileColumn.LOCKED
        letter = get_column_letter(index)
        sheet.column_dimensions[letter].width = WIDTHS.get(spec.key, DEFAULT_WIDTH)
        header = sheet.cell(row=1, column=index)
        header.font = HEADER_FONT
        header.fill = HEADER_LOCKED_FILL if locked else HEADER_EDITABLE_FILL
        header.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        header.border = BORDER
        if spec.key in texts.HEADER_COMMENTS:
            header.comment = Comment(texts.HEADER_COMMENTS[spec.key], texts.COMMENT_AUTHOR)
        for row in range(2, last_row + 1):
            cell = sheet.cell(row=row, column=index)
            cell.border = BORDER
            cell.fill = LOCKED_FILL if locked else EDITABLE_FILL
            cell.protection = Protection(locked=locked)
            if spec.type is FieldType.DATE:
                cell.number_format = DATE_FORMAT
            elif spec.type in (FieldType.TEXT, FieldType.SUPPLIER):
                cell.number_format = TEXT_FORMAT
    sheet.row_dimensions[1].height = HEADER_HEIGHT
    frozen = list(COLUMNS).index(LAST_FROZEN_KEY) + 2  # the first column that scrolls
    sheet.freeze_panes = f"{get_column_letter(frozen)}2"


def _mark_new_revisions(sheet, rows: Sequence[Mapping[str, object]]) -> None:
    """FR-10: a row with the new-revision note gets the new-revision style in both cells."""
    for row_number, row in enumerate(rows, start=2):
        if row["revision_note"] != NEW_REVISION_NOTE:
            continue
        for key in NEW_REVISION_KEYS:
            cell = sheet[f"{COLUMNS[key]}{row_number}"]
            cell.fill = NEW_REVISION_FILL
            cell.font = NEW_REVISION_FONT


def _list_values() -> dict[str, list[str]]:
    """The dropdown values by registry key, in registry order."""
    return {
        "stopped": [YES_NO_LABELS[True], YES_NO_LABELS[False]],
        "stop_reason": [CHOICE_LABELS["stop_reason"][reason] for reason in STOP_REASONS],
    }


def _write_lists(workbook: Workbook) -> dict[str, str]:
    """Write sheet «Lister» and return each dropdown's source range by registry key."""
    sheet = workbook.create_sheet(texts.LISTS_SHEET)
    sources = {}
    for column, (key, values) in enumerate(_list_values().items(), start=1):
        letter = get_column_letter(column)
        label = next(spec.label for spec in FILE_FIELDS if spec.key == key)
        header = sheet.cell(row=1, column=column)
        set_cell(header, label)
        header.font = Font(bold=True)
        for row, value in enumerate(values, start=2):
            set_cell(sheet.cell(row=row, column=column), value)
        sheet.column_dimensions[letter].width = 20
        sources[key] = (
            f"{quote_sheetname(texts.LISTS_SHEET)}!${letter}$2:${letter}${len(values) + 1}"
        )
    sheet.sheet_state = "veryHidden"  # not listed under Unhide in Excel
    sheet.protection.sheet = True
    return sources


def _data_range(key: str, last_row: int) -> str:
    letter = COLUMNS[key]
    return f"{letter}2:{letter}{last_row}"


def _excel_date(day: date) -> str:
    return f"DATE({day.year},{day.month},{day.day})"


def _add_validation(sheet, sources: Mapping[str, str], last_row: int) -> None:
    """FR-9: dates, weight and the two dropdowns, each with a stop-style message."""

    def add(validation: DataValidation, keys, message: tuple[str, str]) -> None:
        validation.allow_blank = True
        validation.errorStyle = "stop"
        validation.showErrorMessage = True
        validation.errorTitle, validation.error = message
        for key in keys:
            validation.add(_data_range(key, last_row))
        sheet.add_data_validation(validation)

    date_keys = [*STAGE_KEYS, "expected_delivery_date"]
    add(
        DataValidation(
            type="date",
            operator="between",
            formula1=_excel_date(MIN_DATE),
            formula2=_excel_date(MAX_DATE),
        ),
        date_keys,
        texts.DATE_ERROR,
    )
    add(
        DataValidation(type="decimal", operator="greaterThan", formula1="0"),
        ["weight"],
        texts.WEIGHT_ERROR,
    )
    add(
        DataValidation(type="list", formula1=sources["stopped"]),
        ["stopped"],
        texts.STOPPED_ERROR,
    )
    add(
        DataValidation(type="list", formula1=sources["stop_reason"]),
        ["stop_reason"],
        texts.STOP_REASON_ERROR,
    )
    add(
        DataValidation(
            type="textLength",
            operator="lessThanOrEqual",
            formula1=str(FIELDS_BY_KEY["comment"].max_length),
        ),
        ["comment"],
        texts.COMMENT_ERROR,
    )


def _quoted(text: str) -> str:
    return '"' + text.replace('"', '""') + '"'


def _add_highlighting(sheet, last_row: int) -> None:
    """FR-9: red for a missing stop reason or comment, orange for a stage out of order."""
    stopped, reason, comment = COLUMNS["stopped"], COLUMNS["stop_reason"], COLUMNS["comment"]
    yes = _quoted(YES_NO_LABELS[True])
    other = _quoted(CHOICE_LABELS["stop_reason"]["other"])
    sheet.conditional_formatting.add(
        _data_range("stop_reason", last_row),
        FormulaRule(formula=[f'AND(${stopped}2={yes},${reason}2="")'], fill=MISSING_FILL),
    )
    sheet.conditional_formatting.add(
        _data_range("comment", last_row),
        FormulaRule(formula=[f'AND(${reason}2={other},${comment}2="")'], fill=MISSING_FILL),
    )
    first = COLUMNS[STAGE_KEYS[0]]
    for previous_key, key in pairwise(STAGE_KEYS):
        column, previous = COLUMNS[key], COLUMNS[previous_key]
        sheet.conditional_formatting.add(
            _data_range(key, last_row),
            FormulaRule(
                formula=[f'AND(${column}2<>"",COUNTBLANK(${first}2:${previous}2)>0)'],
                fill=OUT_OF_ORDER_FILL,
            ),
        )


def _protect(sheet) -> None:
    """Protection without a password: only the unlocked data cells can be changed.

    Inserting and deleting rows and columns stays refused; resizing rows and columns is
    allowed, so the supplier can read long text.
    """
    sheet.protection.sheet = True
    sheet.protection.formatColumns = False
    sheet.protection.formatRows = False


def _write_instructions(workbook: Workbook, first_row: Mapping[str, object] | None) -> None:
    sheet = workbook.create_sheet(texts.INSTRUCTIONS_SHEET, 0)
    sheet.column_dimensions["A"].width = INSTRUCTIONS_WIDTH
    sheet.sheet_view.tabSelected = True
    export_date = first_row["export_date"] if first_row else None
    lines = texts.instructions(
        export_id=str(first_row["export_id"]) if first_row else "",
        export_date=f"{export_date:%d.%m.%Y}" if export_date else "",
        supplier=str(first_row["supplier"]) if first_row else "",
        stopped=_joined(_list_values()["stopped"]),
        stop_reasons=_joined(_list_values()["stop_reason"]),
    )
    for row, (text, bold) in enumerate(lines, start=1):
        cell = sheet.cell(row=row, column=1)
        if text:
            set_cell(cell, text)
        cell.font = Font(bold=bold, size=14 if row == 1 else 11)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    sheet.protection.sheet = True


def _joined(values: Sequence[str]) -> str:
    """«a», «b» eller «c»."""
    quoted = [f"«{value}»" for value in values]
    return ", ".join(quoted[:-1]) + " eller " + quoted[-1]

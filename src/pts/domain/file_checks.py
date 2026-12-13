"""The file checks F1–F4 as results (PRD FR-12, AD-1, AD-8, AD-10).

A check result is a rule ID, a code and named values; the Norwegian texts live in the web
catalogue. `pts/excel` finds F1, F2, F4 and a missing or differing Export ID; the upload
service finds an unknown Export ID. They run in the order F1, F2, F4, F3.
"""

from dataclasses import dataclass, field

F1, F2, F3, F4 = "F1", "F2", "F3", "F4"

# F1: the file cannot be taken in at all.
NOT_XLSX = "not_xlsx"  # the name does not end in .xlsx, or the bytes are not a zip
UNREADABLE = "unreadable"  # a zip that is no readable workbook
TOO_BIG = "too_big"  # values: limit_mb
TOO_BIG_UNCOMPRESSED = "too_big_uncompressed"  # values: limit_mb
MACRO = "macro"
TOO_MANY_ROWS = "too_many_rows"  # values: limit
# F2: the template is not intact.
MISSING_SHEET = "missing_sheet"  # values: sheet
MISSING_COLUMN = "missing_column"  # values: column
# F4: nothing to import.
NO_JOB_ROWS = "no_job_rows"
# F3: the Export ID does not name one PTS export.
MISSING_EXPORT_ID = "missing_export_id"
DIFFERING_EXPORT_IDS = "differing_export_ids"  # values: export_ids (tuple, in file order)
UNKNOWN_EXPORT_ID = "unknown_export_id"  # values: export_id

# Limits (AD-10). The size limits are checked before the file is parsed.
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
MAX_JOB_ROWS = 500


@dataclass(frozen=True)
class FileProblem:
    """One reason a whole file is rejected."""

    rule: str
    code: str
    values: dict[str, object] = field(default_factory=dict)

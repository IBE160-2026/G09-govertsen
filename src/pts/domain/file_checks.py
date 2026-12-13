"""The file checks F1–F5 as results (PRD FR-12, AD-1, AD-8, AD-10).

A check result is a rule ID, a code and named values; the Norwegian texts live in the web
catalogue. `pts/excel` finds F1, F2, F4 and a missing or differing Export ID; the upload
service finds an unknown Export ID; F5 is decided here, by `check_export`. They run in the
order F1, F2, F4, F3, F5.
"""

from dataclasses import dataclass, field

F1, F2, F3, F4, F5 = "F1", "F2", "F3", "F4", "F5"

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
# F5: the file answers an export that may no longer be imported.
OLDER_EXPORT = "older_export"  # values: export_id, latest_export_id, supplier
EXPORT_ALREADY_APPROVED = "export_already_approved"  # values: export_id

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


def check_export(
    export_id: str, latest_export_id: str, supplier: str, has_approved_import: bool
) -> list[FileProblem]:
    """F5 for a file that answers `export_id` of `supplier` (FR-12).

    `latest_export_id` is the supplier's export with the highest number, never the latest
    date (AD-5). The file is refused when it answers an earlier export, and when an import
    from its export has already been approved. Both problems are reported when both hold.
    An empty list means the file passes F5.
    """
    problems = []
    if export_id != latest_export_id:
        problems.append(
            FileProblem(
                F5,
                OLDER_EXPORT,
                {
                    "export_id": export_id,
                    "latest_export_id": latest_export_id,
                    "supplier": supplier,
                },
            )
        )
    if has_approved_import:
        problems.append(FileProblem(F5, EXPORT_ALREADY_APPROVED, {"export_id": export_id}))
    return problems

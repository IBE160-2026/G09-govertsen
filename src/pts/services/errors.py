"""The one application error type that services raise (architecture: Errors)."""

from collections.abc import Sequence

from pts.domain.file_checks import FileProblem


class AppError(Exception):
    """A use case was refused. Nothing was stored. `field_errors` maps field key to code."""

    def __init__(self, code: str, field_errors: dict[str, str] | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.field_errors = field_errors or {}


FILE_REJECTED = "file_rejected"


class FileRejected(AppError):
    """A file check (F1–F5) refused. At upload the file is rejected and nothing is stored;
    at approval (F5) nothing is applied and the import stays pending.

    `problems` holds every file-check result, in the order they were found.
    """

    def __init__(self, problems: Sequence[FileProblem]) -> None:
        super().__init__(FILE_REJECTED)
        self.problems = tuple(problems)


SUPPLIER_HAS_PENDING_IMPORT = "supplier_has_pending_import"


class SupplierHasPendingImport(AppError):
    """The file passed F1–F5, but its supplier already has a pending import (FR-11, Core).

    Nothing was stored. `import_id` is the pending import, so the refusal can link to it.
    """

    def __init__(self, supplier_name: str, import_id: int) -> None:
        super().__init__(SUPPLIER_HAS_PENDING_IMPORT)
        self.supplier_name = supplier_name
        self.import_id = import_id


UPDATE_REFUSED = "update_refused"


class UpdateRefused(AppError):
    """A manual update broke a value rule (FR-28). Nothing was stored. `problems` holds
    every broken rule."""

    def __init__(self, problems: Sequence) -> None:
        super().__init__(UPDATE_REFUSED)
        self.problems = tuple(problems)

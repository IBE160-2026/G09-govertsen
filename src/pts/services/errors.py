"""The one application error type that services raise (architecture: Errors)."""


class AppError(Exception):
    """A use case was refused. Nothing was stored. `field_errors` maps field key to code."""

    def __init__(self, code: str, field_errors: dict[str, str] | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.field_errors = field_errors or {}

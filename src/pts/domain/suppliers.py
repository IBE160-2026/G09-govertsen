"""The supplier name rule (PRD FR-4). Pure."""

import unicodedata
from collections.abc import Iterable

from pts.domain.fields import INVALID, is_invisible, normalize_text

MAX_SUPPLIER_NAME = 100

REQUIRED = "required"
TOO_LONG = "too_long"
BAD_CHARACTERS = "bad_characters"
DUPLICATE = "duplicate"


def validate_supplier_name(
    raw: object, other_names: Iterable[str]
) -> tuple[str | None, str | None]:
    """The name to store: (name, None), or (None, error code). `other_names` are the names of
    the other suppliers; names are unique ignoring case."""
    name = normalize_text(raw)
    if name is None:
        return None, REQUIRED
    if name is INVALID or any(
        unicodedata.category(char).startswith(("C", "Zl", "Zp")) or is_invisible(char)
        for char in name
    ):
        return None, BAD_CHARACTERS
    name = " ".join(name.split())  # double and non-breaking spaces look like one space
    if len(name) > MAX_SUPPLIER_NAME:
        return None, TOO_LONG
    wanted = name.casefold()
    others = (" ".join(unicodedata.normalize("NFC", other).split()) for other in other_names)
    if any(other.casefold() == wanted for other in others):
        return None, DUPLICATE
    return name, None

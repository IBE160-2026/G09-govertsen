"""The one field registry and the per-type normalization functions (AD-6, AD-13).

The registry lists every job column once, in display order: the position in `FIELDS`
is the order. Forms, the supplier file, the comparison and the tables are driven by it.
"""

import re
import unicodedata
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum, StrEnum


class FieldType(StrEnum):
    TEXT = "text"
    DATE = "date"
    DECIMAL = "decimal"
    YES_NO = "yes_no"
    SUPPLIER = "supplier"
    CHOICE = "choice"  # one of `Field.choices`, stored as the English value


class FileColumn(StrEnum):
    """How a field appears in the supplier file (PRD FR-7)."""

    LOCKED = "locked"
    EDITABLE = "editable"
    NONE = "none"  # not in the supplier file, e.g. area


@dataclass(frozen=True)
class Field:
    key: str
    label: str  # Norwegian label, PRD §3.1
    type: FieldType
    required: bool
    file_column: FileColumn
    choices: tuple[str, ...] = ()  # allowed English values of a CHOICE field
    max_length: int | None = None  # most characters a TEXT value may have when stored
    visible_only: bool = False  # TEXT that must not hold invisible characters
    multi_line: bool = False  # TEXT that may hold tabs and line breaks


STAGE_KEYS = ("material", "welded", "inspected", "blasted", "painted", "final_inspection")
_STAGE_LABELS = ("Material", "Sveiset", "Kontrollert", "Sandblåst", "Malt", "Sluttkontroll")
STOP_REASONS = ("drawing_issue", "missing_material", "check_requested", "other")

_L, _E, _N = FileColumn.LOCKED, FileColumn.EDITABLE, FileColumn.NONE

FIELDS: tuple[Field, ...] = (
    Field("job_id", "Jobb-ID", FieldType.TEXT, True, _L),
    Field("room", "Rom", FieldType.TEXT, True, _L, max_length=50),
    Field("area", "Område", FieldType.TEXT, False, _N, max_length=50),
    Field("drawing_number", "Tegningsnummer", FieldType.TEXT, True, _L, max_length=50),
    Field("revision", "Revisjon", FieldType.TEXT, True, _L, max_length=10, visible_only=True),
    Field("supplier", "Leverandør", FieldType.SUPPLIER, True, _L),
    Field("due_date", "Frist", FieldType.DATE, True, _L),
    *(
        Field(key, label, FieldType.DATE, False, _E)
        for key, label in zip(STAGE_KEYS, _STAGE_LABELS, strict=True)
    ),
    Field("weight", "Vekt (kg)", FieldType.DECIMAL, False, _E),
    Field("stopped", "Stoppet", FieldType.YES_NO, False, _E),
    Field("stop_reason", "Årsak til stopp", FieldType.CHOICE, False, _E, STOP_REASONS),
    Field("expected_delivery_date", "Forventet dato levert", FieldType.DATE, False, _E),
    Field(
        "comment",
        "Kommentar / avviksbeskrivelse",
        FieldType.TEXT,
        False,
        _E,
        max_length=1000,
        multi_line=True,
    ),
)

FIELDS_BY_KEY: dict[str, Field] = {field.key: field for field in FIELDS}

# Norwegian labels of stored values (PRD §3.1). One mapping for the supplier file, the
# import and the screens (AD-8): they are part of the registry because the file shows them.
CHOICE_LABELS: dict[str, dict[str, str]] = {
    "stop_reason": {
        "drawing_issue": "Tegningsfeil",
        "missing_material": "Mangler materiale",
        "check_requested": "Ønsker kontroll",
        "other": "Annet",
    },
}
YES_NO_LABELS = {True: "Ja", False: "Nei"}

# Columns of the supplier file that are not job fields (PRD FR-7). Locked.
EXPORT_ID_FIELD = Field("export_id", "Eksport-ID", FieldType.TEXT, True, _L)
EXPORT_DATE_FIELD = Field("export_date", "Eksportdato", FieldType.DATE, True, _L)
REVISION_NOTE_FIELD = Field("revision_note", "Revisjonsmerknad", FieldType.TEXT, False, _L)
# The revision note of a job with a new-revision mark (PRD FR-10): shown in the file and
# stored in the export as it is.
NEW_REVISION_NOTE = "NY REVISJON"


def _file_fields() -> tuple[Field, ...]:
    columns = [EXPORT_ID_FIELD, EXPORT_DATE_FIELD]
    for spec in FIELDS:
        if spec.file_column is FileColumn.NONE:
            continue
        columns.append(spec)
        if spec.key == "revision":
            columns.append(REVISION_NOTE_FIELD)
    return tuple(columns)


# Every column of the supplier file, in FR-7 order: the locked columns, then the editable.
FILE_FIELDS: tuple[Field, ...] = _file_fields()


class Invalid(Enum):
    """Marker for a raw value that has no canonical form. Never applied, never empty."""

    INVALID = "invalid"


INVALID = Invalid.INVALID

_NORWEGIAN_DATE = re.compile(r"([0-9]{1,2})\.([0-9]{1,2})\.([0-9]{4})")
_ISO_DATE = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})")


# Characters that show nothing but are not Unicode format characters (Cf): the
# combining grapheme joiner, the variation selectors, the Hangul fillers and the blank
# Braille pattern.
_INVISIBLE_EXTRA = frozenset(
    "\u034f\u115f\u1160\u3164\u2800" + "".join(chr(code) for code in range(0xFE00, 0xFE10))
)


def is_invisible(char: str) -> bool:
    """A character that shows nothing: a format character (Cf) or one of `_INVISIBLE_EXTRA`."""
    return unicodedata.category(char) == "Cf" or char in _INVISIBLE_EXTRA


def normalize_text(raw: object) -> str | None | Invalid:
    """Trimmed NFC text with line breaks as \\n; empty, blank or only invisible is None."""
    if raw is None:
        return None
    if not isinstance(raw, str):
        return INVALID
    text = unicodedata.normalize("NFC", raw).replace("\r\n", "\n").replace("\r", "\n").strip()
    if all(char.isspace() or is_invisible(char) for char in text):
        return None
    return text


def normalize_date(raw: object) -> date | None | Invalid:
    """A date from `dd.mm.yyyy` or `yyyy-mm-dd` text, or a date; empty or blank is None."""
    if raw is None:
        return None
    if isinstance(raw, date):
        # A datetime (a date subclass) carries a time; how a file cell's datetime maps
        # to a date is decided with the file parser, so it is not accepted here yet.
        return raw if type(raw) is date else INVALID
    if not isinstance(raw, str):
        return INVALID
    text = raw.strip()
    if not text:
        return None
    if match := _NORWEGIAN_DATE.fullmatch(text):
        day, month, year = (int(part) for part in match.groups())
    elif match := _ISO_DATE.fullmatch(text):
        year, month, day = (int(part) for part in match.groups())
    else:
        return INVALID
    try:
        return date(year, month, day)
    except ValueError:  # e.g. 31.02.2026
        return INVALID


# Input rules, so every stored value can be written to the supplier file. [ASSUMPTION]
# limits, recorded in Story 2.2 for the project owner to confirm. The file's date check
# uses the same range.
MIN_DATE = date(2000, 1, 1)
MAX_DATE = date(2099, 12, 31)

# Field error codes of the input rules. Norwegian texts live in the web layer (AD-8).
DATE_OUT_OF_RANGE = "date_out_of_range"
TOO_LONG = "too_long"
CONTROL_CHARACTER = "control_character"
INVISIBLE_CHARACTER = "invisible_character"


def date_error(value: date) -> str | None:
    """The error code of a normalized date outside MIN_DATE to MAX_DATE, or None."""
    return None if MIN_DATE <= value <= MAX_DATE else DATE_OUT_OF_RANGE


def text_error(spec: Field, value: str) -> str | None:
    """The error code of a normalized text that may not be stored in `spec`, or None.

    Refused in every text is what the file's XML cannot hold: control characters (Cc),
    surrogates (Cs) and U+FFFE/U+FFFF. A `multi_line` field may hold tab and line feed;
    other fields may not. A `visible_only` field also refuses invisible characters
    (`is_invisible`), which make equal-looking values differ. Then `max_length` applies.
    """
    allowed = "\t\n\r" if spec.multi_line else ""
    for char in value:
        category = unicodedata.category(char)
        if (category == "Cc" and char not in allowed) or category == "Cs" or char in "\ufffe\uffff":
            return CONTROL_CHARACTER
    if spec.visible_only and any(is_invisible(char) for char in value):
        return INVISIBLE_CHARACTER
    if spec.max_length is not None and len(value) > spec.max_length:
        return TOO_LONG
    return None


def canonical_to_text(value: object) -> str | None:
    """A canonical value as the text kept in history (AD-13, AD-15). None stays None."""
    if value is None:
        return None
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return format(value, "f")
    return str(value)


def canonical_from_text(field_type: FieldType, text: str | None) -> object:
    """The canonical value for history text written by `canonical_to_text`.

    Text that does not fit the field type is returned unchanged, so it can still be shown.
    """
    if text is None:
        return None
    try:
        if field_type is FieldType.DATE:
            return date.fromisoformat(text)
        if field_type is FieldType.DECIMAL:
            return Decimal(text)
    except (ValueError, ArithmeticError):
        return text
    if field_type is FieldType.YES_NO and text in ("true", "false"):
        return text == "true"
    return text

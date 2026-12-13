"""How values are shown on screen: dates `dd.mm.yyyy`, decimal comma, empty as `–`."""

from datetime import date, datetime
from decimal import Decimal

from pts.domain.fields import (
    CHOICE_LABELS,
    FIELDS_BY_KEY,
    YES_NO_LABELS,
    FieldType,
    canonical_from_text,
)
from pts.web.texts import EMPTY, OTHER_FIELD_LABELS

# Types of fields that can appear in history but are not in the registry.
_OTHER_FIELD_TYPES = {"delivered_date": FieldType.DATE}


def show_date(value: date | None) -> str:
    return EMPTY if value is None else value.strftime("%d.%m.%Y")


def show_time(value: datetime) -> str:
    return value.strftime("%d.%m.%Y %H:%M")


def show_value(key: str, value: object) -> str:
    """A canonical value of the registry field `key` as Norwegian screen text."""
    if value is None or value == "":
        return EMPTY
    if isinstance(value, bool):
        return YES_NO_LABELS[value]
    if isinstance(value, datetime):
        return show_time(value)
    if isinstance(value, date):
        return show_date(value)
    if isinstance(value, Decimal):
        return format(value, "f").replace(".", ",")
    return CHOICE_LABELS.get(key, {}).get(value, str(value))


def show_history_value(key: str | None, text: str | None) -> str:
    """A history value, kept as canonical text, as screen text."""
    spec = FIELDS_BY_KEY.get(key) if key else None
    field_type = spec.type if spec else _OTHER_FIELD_TYPES.get(key, FieldType.TEXT)
    return show_value(key or "", canonical_from_text(field_type, text))


def field_label(key: str | None) -> str:
    if key is None:
        return EMPTY
    if key in FIELDS_BY_KEY:
        return FIELDS_BY_KEY[key].label
    return OTHER_FIELD_LABELS.get(key, key)

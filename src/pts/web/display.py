"""How values are shown on screen: dates `dd.mm.yyyy`, decimal comma, empty as `–`."""

from datetime import date, datetime, time
from decimal import Decimal

from pts.domain.cells import CellKind, RawCell
from pts.domain.fields import (
    CHOICE_LABELS,
    FIELDS_BY_KEY,
    FILE_FIELDS,
    YES_NO_LABELS,
    FieldType,
    canonical_from_text,
    is_invisible,
)
from pts.domain.row_rules import RuleResult
from pts.web.texts import EMPTY, OTHER_FIELD_LABELS, ROW_PROBLEMS, and_list

_FILE_LABELS = {spec.key: spec.label for spec in FILE_FIELDS}
# The most characters of a file value that a message repeats.
_SHOWN_LENGTH = 60  # above the longest locked value (50), so a change stays visible

# Types of fields that can appear in history but are not in the registry.
_OTHER_FIELD_TYPES = {"delivered_date": FieldType.DATE, "closed_by_hand": FieldType.YES_NO}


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


def show_cell(cell: RawCell) -> str:
    """A raw file cell as the supplier sees it, shortened when long."""
    value = cell.value
    if cell.kind is CellKind.EMPTY:
        return EMPTY
    if cell.kind is CellKind.BOOL:
        return "SANN" if value else "USANN"  # as Norwegian Excel shows it
    if cell.kind is CellKind.NUMBER:
        text = format(value, "f").replace(".", ",")
    elif isinstance(value, datetime):
        text = show_date(value) if value.time() == time(0, 0) else show_time(value)
    elif isinstance(value, date):
        text = show_date(value)
    else:
        return show_file_text(str(value).strip()) or EMPTY  # only spaces shows as empty
    return _shorten(text)


def show_file_text(text: str) -> str:
    """Text from a file, shortened, with invisible characters written out, so that a value
    that looks right but is not («Ja» with a zero-width space) can be told apart."""
    return _shorten("".join(f"[U+{ord(c):04X}]" if is_invisible(c) else c for c in text))


def _shorten(text: str) -> str:
    return text if len(text) <= _SHOWN_LENGTH else text[:_SHOWN_LENGTH] + "…"


def _or_empty(field: str, value: object) -> str:
    """A value inside a sentence: «tom» rather than the dash of a table cell."""
    return "tom" if value is None else show_value(field, value)


def value_in_sentence(field: str, value: object) -> str:
    return _or_empty(field, value)


def row_problem(result: RuleResult) -> str:
    """The Norwegian message of one broken rule or warning, without the rule ID."""
    values = dict(result.values)
    field = values.get("field")
    if "current" in values and field is not None:  # W12, W14, W15: canonical values
        values["current"] = _or_empty(field, values["current"])
        if "value" in values:
            values["value"] = _or_empty(field, values["value"])
    elif "value" in values:
        values["value"] = show_cell(values["value"])
    for key in ("date", "earlier_date", "time"):
        if key in values:
            values[key] = show_date(values[key]) if values[key] else "ukjent dato"
    if "earlier" in values:
        values["earlier_label"] = _FILE_LABELS[values["earlier"]]
    if "field" in values:
        values["label"] = _FILE_LABELS[values["field"]]
    if "exported" in values:
        values["exported"] = show_value(values["field"], values["exported"])
    for key in ("expected", "due"):
        if key in values:
            values[key] = show_date(values[key])
    if "rows" in values:
        values["rows"] = and_list([str(number) for number in values["rows"]])
    values["allowed"] = and_list(list(CHOICE_LABELS["stop_reason"].values()))
    return ROW_PROBLEMS[result.code].format(**values)

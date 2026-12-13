"""AD-13: the raw cell's text form keeps every value the reader produces, exactly."""

from datetime import date, datetime, time, timedelta
from decimal import Decimal

import pytest

from pts.domain.cells import EMPTY_CELL, CellKind, RawCell, raw_from_text, raw_to_text

ROUND_TRIP = [
    EMPTY_CELL,
    RawCell(CellKind.TEXT, "  tekst med mellomrom  "),
    RawCell(CellKind.TEXT, ""),
    RawCell(CellKind.TEXT, "=1+1 skrevet som tekst"),
    RawCell(CellKind.TEXT, "Leverandør Ålesund – «æøå»\nny linje"),
    RawCell(CellKind.NUMBER, Decimal("64.5")),
    RawCell(CellKind.NUMBER, Decimal("0.1")),
    RawCell(CellKind.NUMBER, Decimal("-3")),
    RawCell(CellKind.NUMBER, Decimal("1E+2")),  # the exponent is kept, not only the value
    RawCell(CellKind.NUMBER, Decimal("1.250")),  # trailing zeros are kept
    RawCell(CellKind.NUMBER, Decimal("-0")),
    RawCell(CellKind.NUMBER, Decimal("1.7976931348623157E+308")),
    RawCell(CellKind.DATE, date(2026, 11, 23)),
    RawCell(CellKind.DATE, datetime(2026, 11, 23)),
    RawCell(CellKind.DATE, datetime(2026, 11, 21, 8, 30, 15, 123456)),
    RawCell(CellKind.DATE, time(8, 30)),
    RawCell(CellKind.DATE, time(23, 59, 59, 999999)),
    RawCell(CellKind.DATE, timedelta(days=1, hours=2, minutes=3, microseconds=4)),
    RawCell(CellKind.DATE, timedelta(0)),
    RawCell(CellKind.DATE, timedelta(days=-1, seconds=5)),
    RawCell(CellKind.BOOL, True),
    RawCell(CellKind.BOOL, False),
    RawCell(CellKind.FORMULA, '=HYPERLINK("http://example.com")'),
    RawCell(CellKind.ERROR, "#DIV/0!"),
]


@pytest.mark.parametrize("cell", ROUND_TRIP, ids=lambda cell: f"{cell.kind}-{cell.value!r}")
def test_ad13_raw_cell_round_trips_through_its_text(cell):
    text = raw_to_text(cell)
    assert text is None or isinstance(text, str)
    back = raw_from_text(cell.kind.value, text)
    assert back == cell
    assert type(back.value) is type(cell.value)  # a date stays a date, not a datetime
    assert repr(back.value) == repr(cell.value)  # e.g. Decimal("1E+2") is not Decimal("100")


def test_ad13_every_kind_is_round_tripped():
    assert {cell.kind for cell in ROUND_TRIP} == set(CellKind)


def test_ad13_text_forms():
    assert raw_to_text(EMPTY_CELL) is None
    assert raw_to_text(RawCell(CellKind.NUMBER, Decimal("64.5"))) == "64.5"
    assert raw_to_text(RawCell(CellKind.BOOL, True)) == "true"
    assert raw_to_text(RawCell(CellKind.DATE, date(2026, 11, 23))) == "date:2026-11-23"
    assert (
        raw_to_text(RawCell(CellKind.DATE, datetime(2026, 11, 23, 8, 30)))
        == "datetime:2026-11-23T08:30:00"
    )
    assert raw_to_text(RawCell(CellKind.DATE, time(8, 30))) == "time:08:30:00"
    assert raw_to_text(RawCell(CellKind.DATE, timedelta(days=2, seconds=3))) == "timedelta:2,3,0"


@pytest.mark.parametrize(
    ("kind", "text"),
    [
        ("empty", "x"),
        ("text", None),
        ("bool", "yes"),
        ("date", "2026-11-23"),
        ("number", "tall"),
        ("unknown", "x"),
    ],
)
def test_ad13_text_that_no_cell_gave_is_refused(kind, text):
    with pytest.raises(ValueError):
        raw_from_text(kind, text)


def test_ad13_a_date_cell_holding_another_type_is_refused():
    with pytest.raises(ValueError):
        raw_to_text(RawCell(CellKind.DATE, "2026-11-23"))

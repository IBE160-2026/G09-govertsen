"""Story 7.2: the stage-order rule W12 (FR-14b)."""

from datetime import date

import pytest

from pts.domain.warnings import stage_warnings

TODAY = date(2026, 11, 27)


def day(number: int) -> date:
    return date(2026, 11, number)


@pytest.mark.parametrize(
    ("dates", "codes"),
    [
        ({}, []),
        ({"material": day(1), "welded": day(1), "inspected": day(2)}, []),
        ({"welded": day(1)}, ["stage_without_earlier"]),
        ({"material": day(5), "welded": day(4)}, ["stage_before_earlier"]),
        ({"material": day(28)}, ["stage_in_future"]),
        ({"material": day(27)}, []),
        ({"material": day(9), "welded": day(3), "inspected": day(5)}, ["stage_before_earlier"] * 2),
    ],
)
def test_w12_cases(dates, codes):
    assert [result.code for result in stage_warnings(dates, TODAY)] == codes

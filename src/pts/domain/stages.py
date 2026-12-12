"""The active stage (PRD glossary). Computed from the stage dates, never stored (AD-7)."""

from collections.abc import Mapping
from datetime import date

from pts.domain.fields import STAGE_KEYS

# The active stage once all six stages have a date, until the job is delivered.
PREPARATION_AND_SHIPPING = "preparation_and_shipping"


def active_stage(stage_dates: Mapping[str, date | None]) -> str:
    """The first stage without a date, or PREPARATION_AND_SHIPPING when all six have one.

    A missing key counts as a stage without a date.
    """
    return next(
        (key for key in STAGE_KEYS if stage_dates.get(key) is None), PREPARATION_AND_SHIPPING
    )

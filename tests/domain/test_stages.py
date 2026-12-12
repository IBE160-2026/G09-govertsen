"""PRD glossary «Aktivt trinn», FR-23: the active stage is computed from the stage dates."""

from datetime import date

from pts.domain.fields import STAGE_KEYS
from pts.domain.stages import PREPARATION_AND_SHIPPING, active_stage

DAY = date(2026, 11, 20)
NO_DATES = dict.fromkeys(STAGE_KEYS)


def test_fr1_new_job_without_dates_is_at_material():
    assert active_stage(NO_DATES) == "material"


def test_fr23_active_stage_is_the_first_stage_without_a_date():
    assert active_stage({**NO_DATES, "material": DAY, "welded": DAY}) == "inspected"


def test_fr23_all_six_dated_is_preparation_and_shipping():
    assert active_stage(dict.fromkeys(STAGE_KEYS, DAY)) == PREPARATION_AND_SHIPPING


def test_fr23_gap_material_empty_and_welded_dated_is_material():
    assert active_stage({**NO_DATES, "welded": DAY}) == "material"

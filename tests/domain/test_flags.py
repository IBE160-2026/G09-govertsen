"""FR-24, AD-7: the flags, one test per consequence, on a fixed date."""

from datetime import date

import pytest

from pts.domain.flags import Flag, job_flags

TODAY = date(2026, 11, 27)
D = date(2026, 11, 1)


def flags(**values):
    job = {"due_date": date(2026, 12, 31)} | values
    return job_flags(job, TODAY)


def test_fr24_expected_delivery_after_due_date_is_delayed():
    assert flags(due_date=date(2026, 11, 27), expected_delivery_date=date(2026, 12, 9)) == (
        Flag.DELAYED,
    )
    assert flags(expected_delivery_date=date(2026, 12, 31)) == ()


@pytest.mark.parametrize(
    ("due", "closed", "delayed"),
    [
        (date(2026, 11, 26), {}, True),
        (date(2026, 11, 27), {}, False),  # the due date has not passed on the day itself
        (date(2026, 11, 26), {"delivered_date": D}, False),
        (date(2026, 11, 26), {"closed_by_hand": True}, False),
    ],
)
def test_fr24_a_passed_due_date_delays_an_open_job(due, closed, delayed):
    assert (Flag.DELAYED in flags(due_date=due, **closed)) is delayed


@pytest.mark.parametrize("closed", [{"delivered_date": D}, {"closed_by_hand": True}])
def test_fr24_a_closed_job_is_never_delayed(closed):
    late = {"due_date": date(2026, 11, 27), "expected_delivery_date": date(2026, 12, 9)}
    assert Flag.DELAYED not in flags(**late, **closed)


def test_fr24_a_delivered_job_is_not_ready_for_inspection():
    assert flags(material=D, welded=D, delivered_date=D) == ()


def test_fr24_ready_for_inspection_at_the_inspection_stages():
    assert flags(material=D, welded=D) == (Flag.READY_FOR_INSPECTION,)
    final = {"material": D, "welded": D, "inspected": D, "blasted": D, "painted": D}
    assert flags(**final) == (Flag.READY_FOR_INSPECTION,)
    assert flags(material=D, welded=D, inspected=D) == ()  # active stage is Sandblåst
    assert flags(welded=D) == ()  # active stage is Material


def test_fr24_stopped_hides_ready_for_inspection():
    assert flags(material=D, welded=D, stopped=True) == (Flag.STOPPED,)


def test_fr24_the_stored_marks_are_flags_and_the_comment_is_not():
    assert flags(new_revision_mark=True, revision_mismatch_flag=True, comment="Sprekk") == (
        Flag.NEW_REVISION,
        Flag.REVISION_MISMATCH,
    )

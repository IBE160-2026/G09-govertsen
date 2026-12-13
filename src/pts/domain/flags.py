"""The flags of a job (PRD FR-24; AD-7). Pure: computed from job data and today's date.

Only the new-revision mark and the revision mismatch flag are stored.
"""

from collections.abc import Mapping
from datetime import date
from enum import StrEnum

from pts.domain.fields import STAGE_KEYS
from pts.domain.jobs import is_open
from pts.domain.stages import active_stage

_INSPECTION_STAGES = ("inspected", "final_inspection")


class Flag(StrEnum):
    """In the order they are shown."""

    STOPPED = "stopped"
    READY_FOR_INSPECTION = "ready_for_inspection"
    DELAYED = "delayed"
    NEW_REVISION = "new_revision"
    REVISION_MISMATCH = "revision_mismatch"


def job_flags(job: Mapping[str, object], today: date) -> tuple[Flag, ...]:
    """`job` holds canonical values by registry key, plus `delivered_date`,
    `closed_by_hand`, `new_revision_mark` and `revision_mismatch_flag`."""
    stopped = bool(job.get("stopped"))
    stage = active_stage({key: job.get(key) for key in STAGE_KEYS})
    due, expected = job["due_date"], job.get("expected_delivery_date")
    is_job_open = is_open(job.get("delivered_date"), bool(job.get("closed_by_hand")))
    # The PRD glossary: only an open job can be delayed.
    delayed = is_job_open and (due < today or (expected is not None and expected > due))
    applies = {
        Flag.STOPPED: stopped,
        # A closed job has no active stage (PRD glossary).
        Flag.READY_FOR_INSPECTION: is_job_open and stage in _INSPECTION_STAGES and not stopped,
        Flag.DELAYED: delayed,
        Flag.NEW_REVISION: bool(job.get("new_revision_mark")),
        Flag.REVISION_MISMATCH: bool(job.get("revision_mismatch_flag")),
    }
    return tuple(flag for flag in Flag if applies[flag])

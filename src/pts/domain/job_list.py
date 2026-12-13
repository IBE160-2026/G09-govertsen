"""The job list: filtering, grouping and sorting (PRD FR-23; AD-7). Pure.

A job is a mapping of registry keys to canonical values.
"""

import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import date

from pts.domain.flags import Flag, job_flags
from pts.domain.jobs import is_open

# The action filters (PRD FR-25) and the flags each one selects.
ACTION_FILTERS: dict[str, frozenset[Flag]] = {
    "stopped": frozenset({Flag.STOPPED}),
    "ready": frozenset({Flag.READY_FOR_INSPECTION}),
    "delayed": frozenset({Flag.DELAYED}),
    "revision": frozenset({Flag.NEW_REVISION, Flag.REVISION_MISMATCH}),
}


@dataclass(frozen=True)
class JobFilter:
    """None means no filter. An empty `area` means the jobs without an area."""

    supplier: str | None = None
    room: str | None = None
    area: str | None = None
    action: str | None = None  # a key of ACTION_FILTERS; an unknown one matches nothing
    include_closed: bool = False
    search: str = ""  # part of Job ID, drawing number, room or comment (FR-34)


_SEARCHED = ("job_id", "drawing_number", "room", "comment")


def _found(job: Mapping[str, object], search: str) -> bool:
    """`search` is part of a searched field, ignoring case and how letters are composed."""
    wanted = unicodedata.normalize("NFC", search.strip()).casefold()
    return not wanted or any(
        wanted in unicodedata.normalize("NFC", str(job.get(key) or "")).casefold()
        for key in _SEARCHED
    )


@dataclass(frozen=True)
class JobGroup:
    area: str | None
    room: str
    jobs: tuple[Mapping[str, object], ...]


def matches(job: Mapping[str, object], wanted: JobFilter, today: date) -> bool:
    """Closed jobs match only with `include_closed` (FR-25)."""
    if not wanted.include_closed and not is_open(
        job.get("delivered_date"), bool(job.get("closed_by_hand"))
    ):
        return False
    if not _found(job, wanted.search):
        return False
    if wanted.action is not None:
        flags = ACTION_FILTERS.get(wanted.action, frozenset())
        if flags.isdisjoint(job_flags(job, today)):
            return False
    pairs = (
        (wanted.supplier, job["supplier"]),
        (wanted.room, job["room"]),
        (wanted.area, job["area"] or ""),
    )
    return all(value is None or value == actual for value, actual in pairs)


def action_counts(
    jobs: Iterable[Mapping[str, object]], wanted: JobFilter, today: date
) -> dict[str, int]:
    """How many jobs each action filter would show beside the other filters (FR-25)."""
    listed = [job for job in jobs if matches(job, replace(wanted, action=None), today)]
    return {
        key: sum(1 for job in listed if not flags.isdisjoint(job_flags(job, today)))
        for key, flags in ACTION_FILTERS.items()
    }


def group_jobs(jobs: Iterable[Mapping[str, object]]) -> tuple[JobGroup, ...]:
    """Groups by area, then room, ignoring case, the jobs without an area last. In a group
    the jobs are sorted by due date, then Job ID."""
    groups: dict[tuple[str | None, str], list[Mapping[str, object]]] = {}
    for job in jobs:
        groups.setdefault((job["area"] or None, job["room"]), []).append(job)

    def order(key: tuple[str | None, str]):
        area, room = key
        return (area is None, (area or "").casefold(), area or "", room.casefold(), room)

    return tuple(
        JobGroup(
            area,
            room,
            tuple(sorted(groups[area, room], key=lambda job: (job["due_date"], job["job_id"]))),
        )
        for area, room in sorted(groups, key=order)
    )

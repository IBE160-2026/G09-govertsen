"""The job list: filtering, grouping and sorting (PRD FR-23; AD-7). Pure.

A job is a mapping of registry keys to canonical values.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class JobFilter:
    """None means no filter. An empty `area` means the jobs without an area."""

    supplier: str | None = None
    room: str | None = None
    area: str | None = None


@dataclass(frozen=True)
class JobGroup:
    area: str | None
    room: str
    jobs: tuple[Mapping[str, object], ...]


def matches(job: Mapping[str, object], wanted: JobFilter) -> bool:
    pairs = (
        (wanted.supplier, job["supplier"]),
        (wanted.room, job["room"]),
        (wanted.area, job["area"] or ""),
    )
    return all(value is None or value == actual for value, actual in pairs)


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

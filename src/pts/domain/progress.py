"""The progress figures (PRD FR-33; AD-7). Pure: jobs as canonical values in, counts out.

Open and delivered jobs are counted; a job closed by hand without a delivery is not.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from pts.domain.fields import STAGE_KEYS


@dataclass(frozen=True)
class Share:
    count: int
    total: int

    @property
    def percent(self) -> int:
        """Whole percent, rounded half up; 0 of nothing is 0."""
        return (200 * self.count + self.total) // (2 * self.total) if self.total else 0


@dataclass(frozen=True)
class Progress:
    total: int
    welded: Share
    surface_treated: Share  # both Blasted and Painted have a date
    delivered: Share
    stages: tuple[tuple[str, Share], ...]  # in stage order
    rooms: tuple[tuple[str, Share], ...]  # registered stage dates of six per job

    @property
    def overall(self) -> Share:
        """Registered stage dates of six per counted job."""
        return Share(sum(share.count for _, share in self.stages), len(STAGE_KEYS) * self.total)


def progress(jobs: Iterable[Mapping[str, object]]) -> Progress:
    counted = [
        job
        for job in jobs
        if job.get("delivered_date") is not None or not job.get("closed_by_hand")
    ]
    total = len(counted)

    def share(wanted) -> Share:
        return Share(sum(1 for job in counted if wanted(job)), total)

    rooms: dict[str, list[Mapping[str, object]]] = {}
    for job in counted:
        rooms.setdefault(job["room"], []).append(job)
    return Progress(
        total,
        share(lambda job: job.get("welded") is not None),
        share(lambda job: job.get("blasted") is not None and job.get("painted") is not None),
        share(lambda job: job.get("delivered_date") is not None),
        tuple((key, share(lambda job, key=key: job.get(key) is not None)) for key in STAGE_KEYS),
        tuple(
            (
                room,
                Share(
                    sum(1 for job in rooms[room] for key in STAGE_KEYS if job.get(key)),
                    len(STAGE_KEYS) * len(rooms[room]),
                ),
            )
            for room in sorted(rooms, key=lambda name: (name.casefold(), name))
        ),
    )

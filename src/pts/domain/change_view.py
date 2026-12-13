"""The change view of an import: what approval would change, job by job (PRD FR-15a;
AD-3, AD-14). Pure: an `ImportEvaluation` in, one `ChangeView` out.

One structure is rendered by one template, live while the import is pending and later
from the log snapshot (AD-3). Changes and counts come only from the write list (AD-14):
a *changed job* is a job with a non-empty write list, and every other compared job is
unchanged.

Rows that are not matched get their rejection in Story 3.5, and the warnings come with
Story 3.6, so they are neither counted nor listed here yet: `rejected` and `warnings`
are empty until then.
"""

from dataclasses import dataclass

from pts.domain.comparison import ImportEvaluation, Write


@dataclass(frozen=True)
class JobChanges:
    """The writes approval would make to one job, in file column order."""

    job_id: str
    writes: tuple[Write, ...]


@dataclass(frozen=True)
class ChangeView:
    """What an import would change. The counts are the lengths of the lists, so they
    always agree with what is shown."""

    changed: tuple[JobChanges, ...]  # in file order
    unchanged: tuple[str, ...]  # Job IDs, in file order
    rejected: tuple[object, ...] = ()  # rejected rows: Story 3.5
    warnings: tuple[object, ...] = ()  # warning results: Story 3.6

    @property
    def changed_count(self) -> int:
        return len(self.changed)

    @property
    def unchanged_count(self) -> int:
        return len(self.unchanged)

    @property
    def rejected_count(self) -> int:
        return len(self.rejected)

    @property
    def warning_count(self) -> int:
        return len(self.warnings)


def build_change_view(evaluation: ImportEvaluation) -> ChangeView:
    """The change view of `evaluation`, from its write list only (AD-14).

    Only matched rows are shown. A job counts once: all its writes are listed under its
    first row, and it is unchanged only when none of its rows writes anything. (A Job ID
    in more than one row is rejected by R7 in Story 3.5.)
    """
    writes: dict[str, list[Write]] = {}
    for row in evaluation.rows:
        if row.matched and row.job_id is not None:
            writes.setdefault(row.job_id, []).extend(row.writes)
    return ChangeView(
        changed=tuple(
            JobChanges(job_id, tuple(found)) for job_id, found in writes.items() if found
        ),
        unchanged=tuple(job_id for job_id, found in writes.items() if not found),
    )

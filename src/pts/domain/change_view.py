"""The change view of an import: what approval would change, job by job (PRD FR-15a;
AD-3, AD-14). Pure: an `ImportEvaluation` in, one `ChangeView` out.

One structure is rendered by one template, live while the import is pending and later
from the log snapshot (AD-3). Changes and counts come only from the write list (AD-14):
a *changed job* is a job with a non-empty write list, and every other compared job is
unchanged.

A rejected row is listed with its broken rules, and its job counts neither as changed nor
as unchanged. The warnings come with Story 3.6: `warnings` is empty until then.
"""

from dataclasses import dataclass

from pts.domain.comparison import ImportEvaluation, Write
from pts.domain.row_rules import R7, RuleResult


@dataclass(frozen=True)
class JobChanges:
    """The writes approval would make to one job, in file column order."""

    job_id: str
    writes: tuple[Write, ...]


@dataclass(frozen=True)
class RejectedRow:
    """A row that is never applied, with every rule it breaks (FR-13)."""

    row_number: int  # the Excel row
    job_id: str | None
    rules: tuple[RuleResult, ...]

    @property
    def needs_row_number(self) -> bool:
        """The Job ID alone does not tell which row: there is none, or it is repeated."""
        return self.job_id is None or any(result.rule == R7 for result in self.rules)


@dataclass(frozen=True)
class ChangeView:
    """What an import would change. The counts are the lengths of the lists, so they
    always agree with what is shown."""

    changed: tuple[JobChanges, ...]  # in file order
    unchanged: tuple[str, ...]  # Job IDs, in file order
    rejected: tuple[RejectedRow, ...] = ()  # in file order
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
    """The change view of `evaluation`, from its write list and rejections (AD-14).

    A row without a broken rule is matched, and its Job ID is in no other row (R6, R7), so
    each such row is one changed or unchanged job.
    """
    changed: list[JobChanges] = []
    unchanged: list[str] = []
    rejected: list[RejectedRow] = []
    for row in evaluation.rows:
        if row.rejected:
            rejected.append(RejectedRow(row.row_number, row.job_id, row.rejections))
        elif row.writes:
            changed.append(JobChanges(row.job_id, row.writes))
        else:
            unchanged.append(row.job_id)
    return ChangeView(tuple(changed), tuple(unchanged), tuple(rejected))

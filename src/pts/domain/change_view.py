"""The change view of an import: what approval would change, job by job (PRD FR-15a;
AD-3, AD-14). Pure: an `ImportEvaluation` in, one `ChangeView` out.

One structure is rendered by one template, live while the import is pending and later
from the log snapshot (AD-3). Changes and counts come only from the write list (AD-14):
a *changed job* is a job with a non-empty write list, and every other compared job is
unchanged.

A rejected row is listed with its broken rules, and its job counts neither as changed nor
as unchanged. Warnings are listed for every row that has them, rejected or not, and also
beside the changes of their job. A stop reason ignored under FR-30 is listed by job.
"""

from dataclasses import dataclass

from pts.domain.comparison import Conflict, ImportEvaluation, Write
from pts.domain.row_rules import R7, RuleResult
from pts.domain.warnings import MISSING_JOB, W13, W14, W15


@dataclass(frozen=True)
class JobChanges:
    """The writes approval would make to one job, in file column order."""

    job_id: str
    writes: tuple[Write, ...]
    warnings: tuple[RuleResult, ...] = ()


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
class JobWarning:
    """One warning of one job."""

    job_id: str | None  # None for a warning about the whole file (W9)
    result: RuleResult
    row_number: int | None = None  # the Excel row, when the Job ID is repeated (R7)


@dataclass(frozen=True)
class JobConflict:
    """One decision the planner makes, or made (FR-15b)."""

    job_id: str
    row_number: int
    conflict: Conflict
    causes: tuple[RuleResult, ...]  # W14 and W15 of the fields it decides


@dataclass(frozen=True)
class ChangeView:
    """What an import would change. The counts are the lengths of the lists, so they
    always agree with what is shown."""

    changed: tuple[JobChanges, ...]  # in file order
    unchanged: tuple[str, ...]  # Job IDs, in file order
    rejected: tuple[RejectedRow, ...] = ()  # in file order
    warnings: tuple[JobWarning, ...] = ()  # one per warning result, in file order
    ignored_stop_reasons: tuple[str, ...] = ()  # Job IDs (FR-30), in file order
    closed: tuple[str, ...] = ()  # Job IDs of closed jobs, never applied (FR-29a)
    conflicts: tuple[JobConflict, ...] = ()  # in file order

    @property
    def unresolved_count(self) -> int:
        return sum(item.conflict.use_file is None for item in self.conflicts)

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
    warnings = [JobWarning(None, result) for result in evaluation.file_warnings]
    ignored: list[str] = []
    closed: list[str] = []
    conflicts: list[JobConflict] = []
    for row in evaluation.rows:
        repeated = any(result.rule == R7 for result in row.rejections)
        number = row.row_number if repeated else None
        warnings.extend(JobWarning(row.job_id, result, number) for result in row.warnings)
        if row.ignored_stop_reason:
            ignored.append(row.job_id)
        if row.closed:  # also when rejected: the planner must see it is closed (FR-29a)
            closed.append(row.job_id)
        for conflict in row.conflicts:
            names = {value.field for value in conflict.fields}
            causes = tuple(w for w in row.warnings if w.values.get("field") in names)
            causes = tuple(w for w in causes if w.rule in (W14, W15))
            conflicts.append(JobConflict(row.job_id, row.row_number, conflict, causes))
        if row.rejected:
            rejected.append(RejectedRow(row.row_number, row.job_id, row.rejections))
        elif row.closed:
            continue
        elif row.writes:
            changed.append(JobChanges(row.job_id, row.writes, row.warnings))
        elif not row.has_conflicts:  # an open decision is neither changed nor unchanged
            unchanged.append(row.job_id)
    warnings.extend(
        JobWarning(job_id, RuleResult(W13, MISSING_JOB)) for job_id in evaluation.missing
    )
    return ChangeView(
        tuple(changed),
        tuple(unchanged),
        tuple(rejected),
        tuple(warnings),
        tuple(ignored),
        tuple(closed),
        tuple(conflicts),
    )

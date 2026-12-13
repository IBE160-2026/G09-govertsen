"""FR-15a, AD-3, AD-14: the change view is built from the write list only."""

from datetime import date
from decimal import Decimal

from pts.domain.change_view import (
    ChangeView,
    JobChanges,
    JobWarning,
    RejectedRow,
    build_change_view,
)
from pts.domain.comparison import ImportEvaluation, Match, RowEvaluation, Write
from pts.domain.row_rules import RuleResult

WELDED = Write("welded", None, date(2026, 11, 24))
WEIGHT = Write("weight", None, Decimal("64.5"))
PAINTED = Write("painted", None, date(2026, 11, 25))


def row(number, job_id, *writes: Write, match: Match = Match.MATCHED, rejections=()):
    return RowEvaluation(number, job_id, match, writes=tuple(writes), rejections=rejections)


def test_fr15a_changed_and_unchanged_jobs_in_file_order():
    evaluation = ImportEvaluation(
        (
            row(2, "PTS-0003"),
            row(3, "PTS-0002", WELDED, WEIGHT),
            row(4, "PTS-0001"),
            row(5, "PTS-0004", PAINTED),
        )
    )
    view = build_change_view(evaluation)
    assert view == ChangeView(
        changed=(
            JobChanges("PTS-0002", (WELDED, WEIGHT)),
            JobChanges("PTS-0004", (PAINTED,)),
        ),
        unchanged=("PTS-0003", "PTS-0001"),
    )
    assert view.rejected == () and view.warnings == ()


def test_ad14_counts_equal_the_lists():
    view = build_change_view(
        ImportEvaluation((row(2, "PTS-0001", WELDED), row(3, "PTS-0002"), row(4, "PTS-0005")))
    )
    assert view.changed_count == len(view.changed) == 1
    assert view.unchanged_count == len(view.unchanged) == 2
    assert view.rejected_count == len(view.rejected) == 0
    assert view.warning_count == len(view.warnings) == 0


def test_ad14_a_job_is_changed_only_by_its_write_list():
    """A field compared but not written (cases 3 to 5) does not make the job changed."""
    view = build_change_view(ImportEvaluation((row(2, "PTS-0001"),)))
    assert view.changed == () and view.unchanged == ("PTS-0001",)


def test_fr13_rejected_rows_are_listed_and_their_jobs_counted_nowhere():
    unknown = RuleResult("R6", "unknown_job")
    duplicate = RuleResult("R7", "duplicate_job_id", {"rows": (3, 5)})
    evaluation = ImportEvaluation(
        (
            row(2, "PTS-0099", match=Match.UNKNOWN_JOB, rejections=(unknown,)),
            row(3, "PTS-0002", rejections=(duplicate,)),
            row(4, "PTS-0001", WELDED),
            row(5, "PTS-0002", rejections=(duplicate,)),
        )
    )
    view = build_change_view(evaluation)
    assert view.changed == (JobChanges("PTS-0001", (WELDED,)),)
    assert view.unchanged == ()
    assert view.rejected == (
        RejectedRow(2, "PTS-0099", (unknown,)),
        RejectedRow(3, "PTS-0002", (duplicate,)),
        RejectedRow(5, "PTS-0002", (duplicate,)),
    )
    assert view.rejected_count == 3


def test_the_row_number_is_needed_only_when_the_job_id_does_not_tell_the_row():
    unknown = RuleResult("R6", "unknown_job")
    assert not RejectedRow(2, "PTS-0099", (unknown,)).needs_row_number
    assert RejectedRow(2, None, (unknown,)).needs_row_number
    assert RejectedRow(2, "PTS-0001", (RuleResult("R7", "duplicate_job_id"),)).needs_row_number


def test_empty_evaluation_gives_an_empty_view():
    view = build_change_view(ImportEvaluation(()))
    assert view == ChangeView((), ())
    assert (view.changed_count, view.unchanged_count) == (0, 0)


def test_the_view_is_computed_the_same_again():
    evaluation = ImportEvaluation((row(2, "PTS-0001", WELDED), row(3, "PTS-0002")))
    assert build_change_view(evaluation) == build_change_view(evaluation)


def test_fr14a_warnings_are_listed_and_shown_with_their_jobs_changes():
    late = RuleResult("W11", "delayed")
    old = RuleResult("W8", "revision_mismatch")
    evaluation = ImportEvaluation(
        (
            RowEvaluation(2, "PTS-0001", Match.MATCHED, writes=(WELDED,), warnings=(old, late)),
            RowEvaluation(3, "PTS-0002", Match.MATCHED, warnings=(old,)),
            RowEvaluation(
                4,
                "PTS-0003",
                Match.MATCHED,
                rejections=(RuleResult("R8", "weight_is_text"),),
                warnings=(late,),
            ),
            RowEvaluation(5, "PTS-0004", Match.MATCHED, ignored_stop_reason=True),
        )
    )
    view = build_change_view(evaluation)
    assert view.changed == (JobChanges("PTS-0001", (WELDED,), (old, late)),)
    assert view.warnings == (
        JobWarning("PTS-0001", old),
        JobWarning("PTS-0001", late),
        JobWarning("PTS-0002", old),
        JobWarning("PTS-0003", late),
    )
    assert view.warning_count == 4
    assert view.ignored_stop_reasons == ("PTS-0004",)
    assert view.unchanged == ("PTS-0002", "PTS-0004")

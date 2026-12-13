"""FR-15a, AD-3, AD-14: the change view is built from the write list only."""

from datetime import date
from decimal import Decimal

from pts.domain.change_view import ChangeView, JobChanges, build_change_view
from pts.domain.comparison import ImportEvaluation, Match, RowEvaluation, Write

WELDED = Write("welded", None, date(2026, 11, 24))
WEIGHT = Write("weight", None, Decimal("64.5"))
PAINTED = Write("painted", None, date(2026, 11, 25))


def row(number: int, job_id: str | None, *writes: Write, match: Match = Match.MATCHED):
    return RowEvaluation(number, job_id, match, writes=tuple(writes))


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


def test_unmatched_rows_are_not_counted_or_listed_until_story_3_5():
    evaluation = ImportEvaluation(
        (
            row(2, "PTS-0099", match=Match.UNKNOWN_JOB),
            row(3, None, match=Match.UNKNOWN_JOB),
            row(4, "PTS-0007", match=Match.OTHER_SUPPLIER),
            row(5, "PTS-0009", match=Match.NOT_IN_EXPORT),
            row(6, "PTS-0001", WELDED),
        )
    )
    view = build_change_view(evaluation)
    assert view.changed == (JobChanges("PTS-0001", (WELDED,)),)
    assert view.unchanged == ()
    assert view.rejected_count == 0


def test_a_job_counts_once_even_in_two_rows():
    view = build_change_view(
        ImportEvaluation(
            (
                row(2, "PTS-0001"),
                row(3, "PTS-0002"),
                row(4, "PTS-0001", WELDED),
                row(5, "PTS-0002"),
            )
        )
    )
    assert view.changed == (JobChanges("PTS-0001", (WELDED,)),)
    assert view.unchanged == ("PTS-0002",)
    assert view.changed_count + view.unchanged_count == 2


def test_empty_evaluation_gives_an_empty_view():
    view = build_change_view(ImportEvaluation(()))
    assert view == ChangeView((), ())
    assert (view.changed_count, view.unchanged_count) == (0, 0)


def test_the_view_is_computed_the_same_again():
    evaluation = ImportEvaluation((row(2, "PTS-0001", WELDED), row(3, "PTS-0002")))
    assert build_change_view(evaluation) == build_change_view(evaluation)

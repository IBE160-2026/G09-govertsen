"""F5 (PRD FR-12, AD-1, AD-5): the file must answer the supplier's latest export, and that
export must have no approved import."""

from pts.domain.file_checks import (
    EXPORT_ALREADY_APPROVED,
    F5,
    OLDER_EXPORT,
    FileProblem,
    check_export,
)

LATEST = "EXP-20261120-0003"
OLDER = "EXP-20261106-0001"
ALFA = "Leverandør Alfa"


def test_f5_latest_export_without_approved_import_passes():
    assert check_export(LATEST, LATEST, ALFA, has_approved_import=False) == []


def test_f5_older_export_names_both_exports():
    assert check_export(OLDER, LATEST, ALFA, has_approved_import=False) == [
        FileProblem(
            F5, OLDER_EXPORT, {"export_id": OLDER, "latest_export_id": LATEST, "supplier": ALFA}
        )
    ]


def test_f5_latest_export_with_approved_import():
    assert check_export(LATEST, LATEST, ALFA, has_approved_import=True) == [
        FileProblem(F5, EXPORT_ALREADY_APPROVED, {"export_id": LATEST})
    ]


def test_f5_older_export_with_approved_import_reports_both():
    problems = check_export(OLDER, LATEST, ALFA, has_approved_import=True)
    assert [(problem.rule, problem.code) for problem in problems] == [
        (F5, OLDER_EXPORT),
        (F5, EXPORT_ALREADY_APPROVED),
    ]


def test_f5_latest_is_decided_by_the_caller_by_number_not_by_id_order():
    # An Export ID that sorts later is still older when it is not the latest by number.
    later_looking = "EXP-20261130-0009"
    problems = check_export(later_looking, LATEST, ALFA, has_approved_import=False)
    assert [problem.code for problem in problems] == [OLDER_EXPORT]

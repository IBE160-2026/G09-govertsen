"""F5 (PRD FR-12, FR-19, AD-1): the file's export must have no approved import. An earlier
export is no longer refused; it gets W9."""

from pts.domain.file_checks import EXPORT_ALREADY_APPROVED, F5, FileProblem, check_export
from pts.domain.warnings import outdated_warnings

LATEST = "EXP-20261120-0003"
OLDER = "EXP-20261106-0001"
ALFA = "Leverandør Alfa"


def test_f5_export_without_approved_import_passes():
    assert check_export(LATEST, has_approved_import=False) == []


def test_f5_export_with_approved_import():
    assert check_export(LATEST, has_approved_import=True) == [
        FileProblem(F5, EXPORT_ALREADY_APPROVED, {"export_id": LATEST})
    ]


def test_w9_names_both_exports_and_only_for_an_earlier_one():
    assert outdated_warnings(LATEST, LATEST, ALFA) == []
    assert [(w.rule, w.values) for w in outdated_warnings(OLDER, LATEST, ALFA)] == [
        ("W9", {"export_id": OLDER, "latest_export_id": LATEST, "supplier": ALFA})
    ]

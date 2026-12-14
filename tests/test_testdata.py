"""FR-26, FR-27a, AD-16: the example files come from the seed and cannot drift from it."""

import importlib.util
from datetime import datetime, time
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile

import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from pts.clock import Clock
from pts.db.tables import Export, ExportRow
from pts.domain.fields import FILE_FIELDS, STAGE_KEYS, canonical_from_text
from pts.excel.package_reader import read_job_package
from pts.excel.supplier_file import cell_value
from pts.services.imports import get_change_view, receive_upload
from pts.services.seed import (
    ALFA,
    ALFA_FIRST_EXPORT,
    ALFA_LATEST_EXPORT,
    BETA,
    BETA_EXPORT,
    DEMO_JOBS,
    DEMO_TODAY,
    init_database,
    reset_database,
)

TESTDATA = Path(__file__).resolve().parents[1] / "testdata"
VALID = TESTDATA / "valid.xlsx"
HEADERS = [spec.label for spec in FILE_FIELDS]
LABELS = {spec.key: spec.label for spec in FILE_FIELDS}


def _builder():
    spec = importlib.util.spec_from_file_location("build_examples", TESTDATA / "build_examples.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_examples = _builder()


def cells(path) -> dict[str, list[list[object]]]:
    """Every cell value of every sheet."""
    workbook = load_workbook(path)
    return {
        sheet.title: [list(row) for row in sheet.iter_rows(values_only=True)]
        for sheet in workbook.worksheets
    }


def jobs_by_id(path) -> dict[str, dict[str, object]]:
    sheet = load_workbook(path)["Jobber"]
    assert [cell.value for cell in sheet[1]] == HEADERS
    rows = (dict(zip(HEADERS, row, strict=True)) for row in sheet.iter_rows(2, values_only=True))
    return {row["Jobb-ID"]: row for row in rows}


@pytest.fixture
def seeded(settings):
    reset_database(settings)
    sessions = init_database(settings)
    yield sessions
    sessions.kw["bind"].dispose()


def test_fr27a_valid_file_is_alfas_latest_export_with_the_documented_updates(seeded):
    with seeded() as session:
        latest = session.scalar(
            select(Export.export_id)
            .where(Export.supplier_id == ALFA)
            .order_by(Export.number.desc())
            .limit(1)
        )
        stored = {
            (job_id, field): value
            for job_id, field, value in session.execute(
                select(ExportRow.job_id, ExportRow.field, ExportRow.value).where(
                    ExportRow.export_id == latest
                )
            )
        }
    assert latest == ALFA_LATEST_EXPORT.export_id
    rows = jobs_by_id(VALID)
    assert sorted(rows) == sorted({job_id for job_id, _ in stored})
    assert {row["Eksport-ID"] for row in rows.values()} == {latest}
    updated = {(job_id, key) for job_id, values in build_examples.UPDATES.items() for key in values}
    assert len(updated) >= 5 and len(build_examples.UPDATES) >= 3  # several jobs
    for job_id, row in rows.items():
        for spec in FILE_FIELDS:
            if (job_id, spec.key) in updated:
                expected = cell_value(spec, build_examples.UPDATES[job_id][spec.key])
            else:
                expected = cell_value(
                    spec, canonical_from_text(spec.type, stored[(job_id, spec.key)])
                )
            assert _plain(row[spec.label]) == expected, (job_id, spec.key)
        assert all(stored[(job_id, key)] is None for key in build_examples.UPDATES.get(job_id, {}))
    # No new-revision note: the seeded marked job belongs to another supplier.
    assert {row["Revisjonsmerknad"] for row in rows.values()} == {None}


def _plain(value: object) -> object:
    """A cell value as read back from the file, as the value the writer was given."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, float | int):
        return Decimal(str(value))
    return value


def test_fr27a_updates_break_no_rule():
    """Stage dates in order and between export and demo date; expected delivery before due."""
    for job_id, row in jobs_by_id(VALID).items():
        stages = [_plain(row[LABELS[key]]) for key in STAGE_KEYS]
        filled = [day for day in stages if day is not None]
        assert stages[: len(filled)] == filled, job_id  # no gap before a filled stage
        assert filled == sorted(filled), job_id
        for key, value in build_examples.UPDATES.get(job_id, {}).items():
            if key in STAGE_KEYS:  # done after the export, not in the future
                assert ALFA_LATEST_EXPORT.export_date < value <= DEMO_TODAY, (job_id, key)
        expected = _plain(row[LABELS["expected_delivery_date"]])
        assert expected is None or expected <= _plain(row[LABELS["due_date"]]), job_id
        weight = _plain(row[LABELS["weight"]])
        assert weight is None or weight > 0, job_id
        assert row[LABELS["stopped"]] in ("Ja", "Nei"), job_id
        if row[LABELS["stopped"]] == "Ja":
            assert row[LABELS["stop_reason"]], job_id


def test_fr27a_readme_states_the_expected_result():
    readme = (TESTDATA / "README.md").read_text(encoding="utf-8")
    assert "`valid.xlsx`" in readme
    assert "All rows accepted, changes shown" in readme
    assert ALFA_LATEST_EXPORT.export_id in readme
    assert f"{DEMO_TODAY:%d.%m.%Y}" in readme
    assert f"`PTS-{len(DEMO_JOBS) + 1:04d}`" in readme


@pytest.fixture(scope="module")
def rebuilt(tmp_path_factory) -> Path:
    """Every example file, built again into a fresh folder."""
    folder = tmp_path_factory.mktemp("rebuilt")
    build_examples.build_examples(folder)
    return folder


XLSX_EXAMPLES = [
    build_examples.VALID,
    build_examples.WRONG_TEMPLATE,
    build_examples.EMPTY,
    build_examples.OLDER_EXPORT,
    build_examples.REUSED_EXPORT,
    *build_examples.INVALID_UPDATES,
    build_examples.UNKNOWN_JOB,
    build_examples.DUPLICATE_JOB_ID,
    build_examples.REVISION_MISMATCH,
    build_examples.LOCKED_CHANGED,
    build_examples.DELAY,
]


@pytest.mark.parametrize("name", XLSX_EXAMPLES)
def test_ad16_rebuilt_xlsx_has_the_same_cells_as_the_committed_file(rebuilt, name):
    assert cells(rebuilt / name) == cells(TESTDATA / name)


def members(path) -> list[tuple[str, tuple, bytes]]:
    with ZipFile(path) as archive:
        return [(m.filename, m.date_time, archive.read(m)) for m in archive.infolist()]


@pytest.mark.parametrize("name", XLSX_EXAMPLES)
def test_ad16_rebuilt_xlsx_has_the_same_content_and_times(rebuilt, name):
    """Fixed timestamps: building again leaves `git status testdata` clean."""
    assert members(rebuilt / name) == members(TESTDATA / name)


def test_ad16_rebuilt_csv_has_the_same_text_as_the_committed_file(rebuilt):
    name = build_examples.NOT_XLSX
    rebuilt_text = (rebuilt / name).read_text(encoding="utf-8")
    assert rebuilt_text.splitlines() == (TESTDATA / name).read_text(encoding="utf-8").splitlines()


def structure(path) -> dict:
    """What a stale or stripped file would lose: protection, checks, highlighting, styles."""
    workbook = load_workbook(path)
    return {
        "lock_structure": bool(workbook.security and workbook.security.lockStructure),
        "sheets": {
            sheet.title: {
                "state": sheet.sheet_state,
                "protected": bool(sheet.protection.sheet),
                "validations": len(sheet.data_validations.dataValidation),
                "formatting_rules": sum(len(cf.rules) for cf in sheet.conditional_formatting),
                "comments": sum(1 for row in sheet.iter_rows() for cell in row if cell.comment),
                "cells": [
                    [
                        (cell.protection.locked, cell.fill.fgColor.rgb, bool(cell.font.bold))
                        for cell in row
                    ]
                    for row in sheet.iter_rows()
                ],
            }
            for sheet in workbook.worksheets
        },
    }


def test_ad16_valid_file_keeps_the_structure_of_the_seeded_export(seeded, settings):
    source = settings.export_dir / f"{ALFA_LATEST_EXPORT.export_id}.xlsx"
    expected = structure(source)
    assert expected["sheets"]["Lister"]["state"] == "veryHidden"
    assert expected["sheets"]["Jobber"]["validations"] > 0
    assert expected["sheets"]["Jobber"]["formatting_rules"] > 0
    assert structure(VALID) == expected


def export_cells(settings) -> list[list[object]]:
    """The cells of sheet «Jobber» of the seeded file the examples are made from."""
    path = settings.export_dir / f"{ALFA_LATEST_EXPORT.export_id}.xlsx"
    return cells(path)["Jobber"]


def test_fr27a_not_xlsx_csv_holds_the_exports_header_and_rows(seeded, settings):
    text = (TESTDATA / build_examples.NOT_XLSX).read_text(encoding="utf-8")
    lines = text.splitlines()
    expected = export_cells(settings)
    assert lines[0].split(";") == HEADERS
    assert len(lines) == len(expected) == 7  # the header and six job rows
    for line, row in zip(lines, expected, strict=True):
        assert line.split(";") == [build_examples._shown(value) for value in row]
    assert "EXP-20261120-0003;20.11.2026;PTS-0001" in lines[1]


def test_fr27a_wrong_template_renames_sveiset_and_clears_the_export_ids(seeded, settings):
    expected = export_cells(settings)
    actual = cells(TESTDATA / build_examples.WRONG_TEMPLATE)["Jobber"]
    sveiset = HEADERS.index("Sveiset")
    export_id = HEADERS.index("Eksport-ID")
    assert actual[0][sveiset] == build_examples.RENAMED_LABEL == "Sveist"
    assert [value for index, value in enumerate(actual[0]) if index != sveiset] == [
        value for index, value in enumerate(expected[0]) if index != sveiset
    ]
    assert len(actual) == len(expected) == 7
    for row, original in zip(actual[1:], expected[1:], strict=True):
        assert row[export_id] is None
        assert original[export_id] == ALFA_LATEST_EXPORT.export_id
        assert row[:export_id] + row[export_id + 1 :] == (
            original[:export_id] + original[export_id + 1 :]
        )


def test_fr27a_empty_has_only_the_header(seeded, settings):
    actual = cells(TESTDATA / build_examples.EMPTY)
    assert actual["Jobber"] == export_cells(settings)[:1]
    assert actual["Jobber"][0] == HEADERS


def test_fr27a_readme_documents_every_example_file():
    readme = (TESTDATA / "README.md").read_text(encoding="utf-8")
    for name in build_examples.EXAMPLES:
        assert f"## `{name}`" in readme, name
        assert (TESTDATA / name).is_file(), name


# `older-export.xlsx` and `reused-export.xlsx` (Story 3.2): each is a seeded export with one
# supplier update. The export must be the one F5 needs: Alfa's older one, Beta's latest.
@pytest.mark.parametrize(
    ("name", "updates", "demo", "supplier", "is_latest"),
    [
        (build_examples.OLDER_EXPORT, build_examples.OLDER_UPDATES, ALFA_FIRST_EXPORT, ALFA, False),
        (build_examples.REUSED_EXPORT, build_examples.REUSED_UPDATES, BETA_EXPORT, BETA, True),
    ],
)
def test_fr27a_f5_example_is_its_export_with_one_update(
    seeded, settings, name, updates, demo, supplier, is_latest
):
    assert build_examples.SOURCES[name] == demo
    with seeded() as session:
        latest = session.scalar(
            select(Export.export_id)
            .where(Export.supplier_id == supplier)
            .order_by(Export.number.desc())
            .limit(1)
        )
    assert (latest == demo.export_id) is is_latest
    exported = cells(settings.export_dir / f"{demo.export_id}.xlsx")
    actual = cells(TESTDATA / name)
    assert actual.keys() == exported.keys()
    assert actual["Lister"] == exported["Lister"]
    header, *rows = exported["Jobber"]
    assert actual["Jobber"][0] == header == HEADERS
    assert len(actual["Jobber"]) == len(exported["Jobber"])
    assert sum(len(values) for values in updates.values()) == 1  # exactly one update
    changed = []
    for row, original in zip(actual["Jobber"][1:], rows, strict=True):
        job_id = original[HEADERS.index("Jobb-ID")]
        assert row[HEADERS.index("Eksport-ID")] == demo.export_id
        for index, spec in enumerate(FILE_FIELDS):
            if spec.key in updates.get(job_id, {}):
                assert original[index] is None, (job_id, spec.key)
                assert _plain(row[index]) == updates[job_id][spec.key], (job_id, spec.key)
                assert demo.export_date < updates[job_id][spec.key] <= DEMO_TODAY
                changed.append((job_id, spec.key))
            else:
                assert row[index] == original[index], (job_id, spec.key)
    assert changed == [(job_id, key) for job_id, values in updates.items() for key in values]
    assert structure(TESTDATA / name) == structure(settings.export_dir / f"{demo.export_id}.xlsx")


def test_fr27a_readme_states_the_f5_results():
    readme = (TESTDATA / "README.md").read_text(encoding="utf-8")
    assert ALFA_FIRST_EXPORT.export_id in readme
    assert BETA_EXPORT.export_id in readme
    assert "pts-reset" in readme and "Several imports can be pending" in readme


# The example files of the row rules and warnings (Stories 3.5, 3.6): the rules of each
# rejected row, the jobs with changes and the unchanged jobs, when uploaded after a reset.
ALFA_JOBS = [f"PTS-000{number}" for number in range(1, 7)]
BETA_JOBS = ["PTS-0007", "PTS-0008", "PTS-0009"]
# (job, rule) per warning; a file that is not named gives none. Both files of Alfa's older
# export meet the same later changes.
OLDER_WARNINGS = [(None, "W9"), ("PTS-0004", "W15"), ("PTS-0004", "W15"), ("PTS-0006", "W15")]
WARNINGS = {
    "older-export.xlsx": [
        (None, "W9"),
        ("PTS-0004", "W15"),
        ("PTS-0004", "W15"),
        ("PTS-0006", "W15"),
    ],
    "outdated-export.xlsx": [
        (None, "W9"),
        ("PTS-0004", "W15"),
        ("PTS-0004", "W15"),
        ("PTS-0006", "W15"),
    ],
    "missing-job.xlsx": [("PTS-0005", "W13")],
    "stage-out-of-order.xlsx": [(f"PTS-000{n}", "W12") for n in (1, 3, 4, 5)],
    build_examples.REUSED_EXPORT: [("PTS-0008", "W8")],
    build_examples.REVISION_MISMATCH: [("PTS-0008", "W8")],
    build_examples.LOCKED_CHANGED: [("PTS-0001", "W10"), ("PTS-0001", "W10")],
    build_examples.DELAY: [("PTS-0003", "W11")],
    "unknown-job.xlsx": [("PTS-0006", "W13")],  # its row was replaced
    "duplicate-job-id.xlsx": [("PTS-0006", "W13")],  # its row was replaced
}
ROW_RESULTS = {
    "older-export.xlsx": ({}, ["PTS-0002"], [f"PTS-000{n}" for n in (1, 3, 4, 5, 6)]),
    "outdated-export.xlsx": ({}, ["PTS-0001"], [f"PTS-000{n}" for n in (2, 3, 5, 6)]),
    build_examples.REUSED_EXPORT: ({}, ["PTS-0007"], ["PTS-0008", "PTS-0009"]),
    build_examples.REVISION_MISMATCH: ({}, [], BETA_JOBS),
    build_examples.LOCKED_CHANGED: ({}, [], ALFA_JOBS),
    build_examples.DELAY: ({}, ["PTS-0003"], [j for j in ALFA_JOBS if j != "PTS-0003"]),
    build_examples.VALID: (
        {},
        ["PTS-0001", "PTS-0002", "PTS-0003", "PTS-0004"],
        ["PTS-0005", "PTS-0006"],
    ),
    build_examples.INVALID_STOPPED: (
        {(2, "PTS-0001"): ["R1"], (3, "PTS-0002"): ["R2"]},
        [],
        ["PTS-0003", "PTS-0004", "PTS-0005", "PTS-0006"],
    ),
    build_examples.INVALID_DATE: (
        {(2, "PTS-0001"): ["R5"]},
        ["PTS-0002"],
        ["PTS-0003", "PTS-0004", "PTS-0005", "PTS-0006"],
    ),
    build_examples.INVALID_WEIGHT: (
        {(3, "PTS-0002"): ["R8"], (4, "PTS-0003"): ["R8"], (5, "PTS-0004"): ["R8"]},
        ["PTS-0006"],
        ["PTS-0001", "PTS-0005"],
    ),
    build_examples.INVALID_COMMENT: (
        {(2, "PTS-0001"): ["R9"]},
        ["PTS-0002"],
        ["PTS-0003", "PTS-0004", "PTS-0005", "PTS-0006"],
    ),
    build_examples.UNKNOWN_JOB: (
        {(7, "PTS-9999"): ["R6"]},
        [],
        ["PTS-0001", "PTS-0002", "PTS-0003", "PTS-0004", "PTS-0005"],
    ),
    build_examples.DUPLICATE_JOB_ID: (
        {(6, "PTS-0005"): ["R7"], (7, "PTS-0005"): ["R7"]},
        [],
        ["PTS-0001", "PTS-0002", "PTS-0003", "PTS-0004"],
    ),
    "stage-out-of-order.xlsx": (
        {},
        ["PTS-0001", "PTS-0003", "PTS-0004", "PTS-0005"],
        ["PTS-0002", "PTS-0006"],
    ),
    "missing-job.xlsx": ({}, [], ["PTS-0001", "PTS-0002", "PTS-0003", "PTS-0004", "PTS-0006"]),
}


@pytest.mark.parametrize("name", ROW_RESULTS)
def test_fr27a_example_gives_its_result_per_row(seeded, settings, name):
    clock = Clock(DEMO_TODAY, datetime.combine(DEMO_TODAY, time(9, 0)))
    data = (TESTDATA / name).read_bytes()
    with seeded() as session:
        accepted = receive_upload(session, settings, clock, name, data, "Tester")
    with seeded() as session:
        view = get_change_view(session, accepted.import_id).view
    rejected, changed, unchanged = ROW_RESULTS[name]
    assert {
        (row.row_number, row.job_id): [result.rule for result in row.rules] for row in view.rejected
    } == rejected
    assert [job.job_id for job in view.changed] == changed
    assert list(view.unchanged) == unchanged
    assert [(item.job_id, item.result.rule) for item in view.warnings] == WARNINGS.get(name, [])


@pytest.mark.parametrize("name", ["job-package.xlsx", "job-package-template.xlsx"])
def test_fr31_job_package_files_are_rebuilt_alike_and_keep_text_cells(tmp_path, name):
    build_examples.build_job_packages(tmp_path)
    assert cells(tmp_path / name) == cells(TESTDATA / name)
    assert members(tmp_path / name) == members(TESTDATA / name)
    content = read_job_package(name, (TESTDATA / name).read_bytes())
    assert content and all(hasattr(row, "row_number") for row in content)
    sheet = load_workbook(TESTDATA / name)["Jobbpakke"]
    for row in (2, 8, 501):
        assert [sheet.cell(row=row, column=c).number_format for c in (1, 3, 4)] == ["@"] * 3

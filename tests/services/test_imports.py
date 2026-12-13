"""FR-11, FR-12, AD-2, AD-10: receiving an upload on a seeded temporary SQLite file."""

import re

import pytest
from sqlalchemy import select

import pts.services.imports as imports_module
from pts.clock import Clock
from pts.db.tables import Base
from pts.domain.file_checks import (
    F1,
    F2,
    F3,
    F4,
    MISSING_COLUMN,
    MISSING_EXPORT_ID,
    NO_JOB_ROWS,
    NOT_XLSX,
    UNKNOWN_EXPORT_ID,
)
from pts.services.errors import AppError, FileRejected
from pts.services.imports import UPLOAD_FAILED, receive_upload
from pts.services.seed import DEMO_TODAY, init_database, reset_database

CLOCK = Clock(DEMO_TODAY)
UNKNOWN_ID = "EXP-20261127-0099"


@pytest.fixture
def sessions(settings):
    reset_database(settings)
    sessions = init_database(settings)
    yield sessions
    sessions.kw["bind"].dispose()


def receive(sessions, settings, name, data):
    with sessions() as session:
        return receive_upload(session, settings, CLOCK, name, data)


def stored_files(settings) -> list:
    folder = settings.upload_dir
    return sorted(folder.iterdir()) if folder.exists() else []


def snapshot(sessions) -> dict:
    """Every row of every table, as plain tuples."""
    with sessions() as session:
        return {
            table.name: sorted(tuple(row) for row in session.execute(select(table)))
            for table in Base.metadata.sorted_tables
        }


def with_export_id(xlsx_files, export_id):
    def change(sheet):
        for row in range(2, sheet.max_row + 1):
            sheet.cell(row=row, column=1).value = export_id

    return xlsx_files.edit(xlsx_files.example("valid.xlsx"), change)


def test_fr12_accepted_file_is_stored_under_a_generated_name(sessions, settings, xlsx_files):
    data = xlsx_files.example("valid.xlsx")
    accepted = receive(sessions, settings, "valid.xlsx", data)
    assert accepted.export_id == "EXP-20261120-0003"
    assert accepted.supplier_name == "Leverandør Alfa"
    assert accepted.row_count == 6
    assert accepted.file_name == "valid.xlsx"
    files = stored_files(settings)
    assert [path.name for path in files] == [accepted.stored_name]
    assert accepted.stored_name != "valid.xlsx"
    assert re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{32}\.xlsx", accepted.stored_name)
    assert files[0].read_bytes() == data


def test_fr12_two_uploads_of_the_same_file_get_two_names(sessions, settings, xlsx_files):
    data = xlsx_files.example("valid.xlsx")
    first = receive(sessions, settings, "valid.xlsx", data)
    second = receive(sessions, settings, "valid.xlsx", data)
    assert first.stored_name != second.stored_name
    assert len(stored_files(settings)) == 2


def test_f3_unknown_export_id_is_named(sessions, settings, xlsx_files):
    with pytest.raises(FileRejected) as rejected:
        receive(sessions, settings, "x.xlsx", with_export_id(xlsx_files, UNKNOWN_ID))
    assert [(p.rule, p.code, p.values) for p in rejected.value.problems] == [
        (F3, UNKNOWN_EXPORT_ID, {"export_id": UNKNOWN_ID})
    ]
    assert stored_files(settings) == []


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("not-xlsx.csv", [(F1, NOT_XLSX)]),
        ("wrong-template.xlsx", [(F2, MISSING_COLUMN), (F3, MISSING_EXPORT_ID)]),
        ("empty.xlsx", [(F4, NO_JOB_ROWS)]),
    ],
)
def test_fr12_rejected_example_raises_every_problem_and_stores_nothing(
    sessions, settings, xlsx_files, name, expected
):
    with pytest.raises(FileRejected) as rejected:
        receive(sessions, settings, name, xlsx_files.example(name))
    assert rejected.value.code == "file_rejected"
    assert [(p.rule, p.code) for p in rejected.value.problems] == expected
    assert stored_files(settings) == []


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("valid.xlsx", None),
        ("not-xlsx.csv", [(F1, NOT_XLSX)]),
        ("wrong-template.xlsx", [(F2, MISSING_COLUMN), (F3, MISSING_EXPORT_ID)]),
        ("empty.xlsx", [(F4, NO_JOB_ROWS)]),
        ("unknown", [(F3, UNKNOWN_EXPORT_ID)]),
    ],
)
def test_fr17_job_and_export_data_unchanged_after_any_upload(
    sessions, settings, xlsx_files, name, expected
):
    before = snapshot(sessions)
    assert before["job"] and before["export"] and before["export_row"]
    if name == "unknown":
        file_name, data = "x.xlsx", with_export_id(xlsx_files, UNKNOWN_ID)
    else:
        file_name, data = name, xlsx_files.example(name)
    if expected is None:
        assert receive(sessions, settings, file_name, data).row_count == 6
    else:
        with pytest.raises(FileRejected) as rejected:
            receive(sessions, settings, file_name, data)
        assert [(p.rule, p.code) for p in rejected.value.problems] == expected
    assert snapshot(sessions) == before


def test_failed_save_leaves_no_file(sessions, settings, xlsx_files, monkeypatch):
    def failing_replace(source, target):
        raise OSError("disk full")

    monkeypatch.setattr(imports_module.os, "replace", failing_replace)
    with pytest.raises(AppError) as failed:
        receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    assert failed.value.code == UPLOAD_FAILED
    assert isinstance(failed.value.__cause__, OSError)
    assert stored_files(settings) == []


def test_reset_empties_the_upload_folder(sessions, settings, xlsx_files):
    receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    assert len(stored_files(settings)) == 1
    sessions.kw["bind"].dispose()
    reset_database(settings)
    assert stored_files(settings) == []

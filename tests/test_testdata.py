"""FR-26, FR-27a, AD-16: `testdata/valid.xlsx` comes from the seed and cannot drift from it."""

import importlib.util
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from pts.db.tables import Export, ExportRow
from pts.domain.fields import FILE_FIELDS, STAGE_KEYS, canonical_from_text
from pts.excel.supplier_file import cell_value
from pts.services.seed import (
    ALFA,
    ALFA_LATEST_EXPORT,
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
    spec = importlib.util.spec_from_file_location("build_valid", TESTDATA / "build_valid.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_valid = _builder()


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
    updated = {(job_id, key) for job_id, values in build_valid.UPDATES.items() for key in values}
    assert len(updated) >= 5 and len(build_valid.UPDATES) >= 3  # several jobs
    for job_id, row in rows.items():
        for spec in FILE_FIELDS:
            if (job_id, spec.key) in updated:
                expected = cell_value(spec, build_valid.UPDATES[job_id][spec.key])
            else:
                expected = cell_value(
                    spec, canonical_from_text(spec.type, stored[(job_id, spec.key)])
                )
            assert _plain(row[spec.label]) == expected, (job_id, spec.key)
        assert all(stored[(job_id, key)] is None for key in build_valid.UPDATES.get(job_id, {}))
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
        for key, value in build_valid.UPDATES.get(job_id, {}).items():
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


def test_ad16_rebuilt_file_has_the_same_cells_as_the_committed_valid_file(tmp_path):
    rebuilt = tmp_path / "valid.xlsx"
    build_valid.build_valid(rebuilt)
    assert cells(rebuilt) == cells(VALID)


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

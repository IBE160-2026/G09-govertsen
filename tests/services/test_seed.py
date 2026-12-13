"""FR-26, AD-16: `pts-reset` loads fixed fictional jobs and exports through the production code."""

import logging
import re
from datetime import date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

import pts.services.seed as seed_module
from pts.clock import Clock
from pts.db.tables import Export, ExportRow, Job
from pts.domain.fields import FIELDS, STAGE_KEYS, STOP_REASONS, FieldType, date_error, text_error
from pts.domain.flags import Flag, job_flags
from pts.domain.stages import PREPARATION_AND_SHIPPING
from pts.services.exports import generate_supplier_file
from pts.services.jobs import create_job, list_jobs
from pts.services.seed import (
    ALFA,
    ALFA_FIRST_EXPORT,
    ALFA_LATEST_EXPORT,
    BETA,
    BETA_EXPORT,
    DEMO_JOBS,
    DEMO_TODAY,
    EXPORTED_JOB_COUNT,
    GAMMA,
    NEW_REVISION,
    NEW_REVISION_JOB,
    SUPPLIERS,
    init_database,
    reset_database,
)
from pts.web.app import create_app

USER = "Planlegger (demo)"
BASE = "http://127.0.0.1:8000"


@pytest.fixture
def sessions(settings):
    reset_database(settings)
    sessions = init_database(settings)
    yield sessions
    sessions.kw["bind"].dispose()


def jobs(sessions) -> dict[str, Job]:
    with sessions() as session:
        return {job.job_id: job for job in session.scalars(select(Job).order_by(Job.job_id))}


def test_fr26_fixed_fictional_jobs_for_the_three_suppliers(sessions):
    seeded = jobs(sessions)
    assert list(seeded) == [f"PTS-{n:04d}" for n in range(1, len(DEMO_JOBS) + 1)]
    assert {job.supplier_id for job in seeded.values()} == {
        supplier_id for supplier_id, _ in SUPPLIERS
    }
    assert all(job.drawing_number.startswith("DEMO-") for job in seeded.values())
    assert len({job.room for job in seeded.values()}) >= 3
    assert {job.area for job in seeded.values()} == {"Område A", "Område B", None}
    assert any(job.material and job.welded for job in seeded.values())
    assert any(job.weight is not None for job in seeded.values())
    assert any(job.stopped and job.stop_reason for job in seeded.values())


def test_fr26_exports_with_fixed_ids_two_for_alfa_one_for_beta(sessions, settings):
    with sessions() as session:
        exports = session.execute(
            select(
                Export.export_id,
                Export.supplier_id,
                Export.number,
                Export.export_date,
                Export.created_at,
            ).order_by(Export.sequence_number)
        ).all()
    assert [tuple(row) for row in exports] == [
        (ALFA_FIRST_EXPORT.export_id, ALFA, 1, date(2026, 11, 6), datetime(2026, 11, 6, 12)),
        (BETA_EXPORT.export_id, BETA, 1, date(2026, 11, 13), datetime(2026, 11, 13, 12)),
        (ALFA_LATEST_EXPORT.export_id, ALFA, 2, date(2026, 11, 20), datetime(2026, 11, 20, 12)),
    ]
    for export_id, *_ in exports:
        assert (settings.export_dir / f"{export_id}.xlsx").is_file()


def test_fr26_the_two_alfa_exports_differ(sessions):
    def values(export_id):
        with sessions() as session:
            rows = session.execute(
                select(ExportRow.job_id, ExportRow.field, ExportRow.value).where(
                    ExportRow.export_id == export_id,
                    ExportRow.field.not_in(("export_id", "export_date")),
                )
            )
            return {(job, field): value for job, field, value in rows}

    first, latest = values(ALFA_FIRST_EXPORT.export_id), values(ALFA_LATEST_EXPORT.export_id)
    assert first.keys() == latest.keys()
    assert first != latest


def test_fr26_beta_job_got_a_new_revision_after_beta_export(sessions):
    job = jobs(sessions)[NEW_REVISION_JOB]
    assert (job.supplier_id, job.revision, job.new_revision_mark) == (BETA, NEW_REVISION, True)
    with sessions() as session:
        exported = session.scalar(
            select(ExportRow.value).where(
                ExportRow.export_id == BETA_EXPORT.export_id,
                ExportRow.job_id == NEW_REVISION_JOB,
                ExportRow.field == "revision",
            )
        )
    assert exported != NEW_REVISION
    # No other job is marked, so Alfa's latest file has no revision note or warning.
    assert [j.job_id for j in jobs(sessions).values() if j.new_revision_mark] == [NEW_REVISION_JOB]
    with sessions() as session:
        notes = session.scalars(
            select(ExportRow.value).where(
                ExportRow.export_id == ALFA_LATEST_EXPORT.export_id,
                ExportRow.field == "revision_note",
            )
        )
        assert set(notes) == {None}


def test_fr26_next_job_and_export_continue_after_the_seeded_ids(sessions, settings):
    data = {
        "room": "0101",
        "area": "",
        "drawing_number": "DEMO-9001",
        "revision": "A",
        "supplier": str(GAMMA),
        "due_date": "09.12.2026",
    }
    with sessions() as session:
        assert create_job(session, data, USER) == f"PTS-{len(DEMO_JOBS) + 1:04d}"
        result = generate_supplier_file(session, GAMMA, settings, Clock(DEMO_TODAY), USER)
    assert result.export_id == "EXP-20261127-0004"


def test_fr26_leverandorer_shows_the_seeded_last_sent_dates(settings):
    reset_database(settings)
    html = TestClient(create_app(settings), base_url=BASE).get("/leverandorer").text
    rows = re.findall(r'<th scope="row">([^<]*)</th>\s*<td class="nowrap">([^<]*)</td>', html)
    assert dict(rows) == {
        "Leverandør Alfa": "20.11.2026",  # the latest of Alfa's two exports
        "Leverandør Beta": "13.11.2026",
        "Leverandør Gamma": "–",
    }


def test_fr26_seeded_job_values_follow_the_domain_rules(sessions):
    """A later edit of the seed cannot slip invalid demo data in."""
    for job_id, job in jobs(sessions).items():
        for spec in FIELDS:
            value = getattr(job, spec.key, None)
            if value is None:
                continue
            if spec.type is FieldType.DATE:
                assert date_error(value) is None, (job_id, spec.key)
            elif spec.type is FieldType.TEXT:
                assert text_error(spec, value) is None, (job_id, spec.key)
        stages = [getattr(job, key) for key in STAGE_KEYS]
        done = [day for day in stages if day is not None]
        assert stages[: len(done)] == done, job_id  # stages in order, no gap
        assert done == sorted(done), job_id
        assert all(day <= DEMO_TODAY for day in done), job_id
        assert job.weight is None or job.weight > 0, job_id
        if job.stopped:
            assert job.stop_reason in STOP_REASONS, job_id
        else:
            assert job.stop_reason is None, job_id
        if job.stop_reason == "other":
            assert job.comment, job_id
        if job.expected_delivery_date is not None:
            assert job.expected_delivery_date <= job.due_date, job_id  # not after the due date


@pytest.mark.parametrize(
    "values", [{"PTS-9999": {"material": date(2026, 11, 2)}}, {"PTS-0001": {"room": "0102"}}]
)
def test_seed_values_for_a_missing_job_or_a_locked_or_unknown_field_are_refused(settings, values):
    reset_database(settings)
    sessions = init_database(settings)
    try:
        with sessions() as session, pytest.raises(RuntimeError):
            seed_module._set_supplier_values(session, values)
        with sessions() as session, pytest.raises(RuntimeError):
            seed_module._set_supplier_values(session, {"PTS-0001": {"no_such_field": 1}})
    finally:
        sessions.kw["bind"].dispose()


def test_fr26_failed_demo_seed_leaves_no_database_and_no_files(settings, monkeypatch):
    def failing_revision(*args):
        raise RuntimeError("seed failed")

    monkeypatch.setattr(seed_module, "register_new_revision", failing_revision)
    with pytest.raises(RuntimeError):
        reset_database(settings)
    assert not settings.database_path.exists()
    assert list(settings.export_dir.iterdir()) == []


def test_a_failing_cleanup_after_a_failed_seed_does_not_hide_the_error(
    settings, monkeypatch, caplog
):
    def failing_revision(*args):
        raise RuntimeError("seed failed")

    delete = seed_module._delete_generated
    calls = []

    def delete_then_fail(settings):
        calls.append(settings)
        if len(calls) > 1:  # the cleanup after the failure
            raise OSError("file in use")
        delete(settings)

    monkeypatch.setattr(seed_module, "register_new_revision", failing_revision)
    monkeypatch.setattr(seed_module, "_delete_generated", delete_then_fail)
    with caplog.at_level(logging.ERROR, logger="pts"), pytest.raises(RuntimeError) as raised:
        reset_database(settings)
    assert str(raised.value) == "seed failed"
    assert "after a failed reset" in caplog.text


def test_fr26_every_flag_every_stage_and_delivered_jobs(sessions):
    with sessions() as session:
        listed = list_jobs(session)
    assert {flag for job in listed for flag in job_flags(job, DEMO_TODAY)} == set(Flag)
    open_jobs = [job for job in listed if job["delivered_date"] is None]
    assert {job["active_stage"] for job in open_jobs} == {*STAGE_KEYS, PREPARATION_AND_SHIPPING}
    assert len(listed) - len(open_jobs) == 2


def test_fr26_the_documented_progress_figures(sessions):
    with sessions() as session:
        listed = list_jobs(session)
    figures = (
        len(listed),
        sum(1 for job in listed if job["welded"]),
        sum(1 for job in listed if job["blasted"] and job["painted"]),
        sum(1 for job in listed if job["delivered_date"]),
    )
    readme = (Path(__file__).resolve().parents[2] / "testdata/README.md").read_text("utf-8")
    assert "| {} | {} | {} | {} |".format(*figures) in readme


def test_fr29a_seeded_deliveries_follow_the_stages_and_later_jobs_are_in_no_export(sessions):
    with sessions() as session:
        listed = {job["job_id"]: job for job in list_jobs(session)}
    delivered = [job for job in listed.values() if job["delivered_date"]]
    for job in delivered:
        assert job["final_inspection"] <= job["delivered_date"] <= DEMO_TODAY
    for demo in DEMO_JOBS[EXPORTED_JOB_COUNT:]:
        assert listed[demo.job_id]["last_export_date"] is None

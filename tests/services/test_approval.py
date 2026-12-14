"""FR-18, FR-22, FR-24, AD-4: approving a pending import on a seeded temporary database."""

import json
import threading
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import select

import pts.services.imports as imports_module
from pts.clock import Clock
from pts.db.tables import (
    APPROVED,
    PENDING,
    Base,
    HistoryEntry,
    ImportLog,
    Job,
    PendingImport,
)
from pts.domain.file_checks import EXPORT_ALREADY_APPROVED
from pts.services.errors import AppError, FileRejected
from pts.services.exports import generate_supplier_file
from pts.services.imports import (
    IMPORT_CHANGED,
    IMPORT_DECIDED,
    UNKNOWN_IMPORT,
    approve_import,
    get_change_view,
    receive_upload,
    reject_import,
)
from pts.services.jobs import register_new_revision
from pts.services.seed import ALFA, DEMO_TODAY, init_database, reset_database

TESTDATA = Path(__file__).resolve().parents[2] / "testdata"
NOW = datetime(2026, 11, 27, 9, 30)
CLOCK = Clock(DEMO_TODAY, NOW)
USER = "Planlegger (test)"
SEEDED_FLAG = "PTS-0013"  # set by the seed; no import of this test touches it


@pytest.fixture
def sessions(settings):
    reset_database(settings)
    sessions = init_database(settings)
    yield sessions
    sessions.kw["bind"].dispose()


def upload(sessions, settings, name, data=None) -> int:
    data = (TESTDATA / name).read_bytes() if data is None else data
    with sessions() as session:
        return receive_upload(session, settings, CLOCK, name, data, USER).import_id


def seen(sessions, import_id):
    with sessions() as session:
        return get_change_view(session, import_id)


def approve(sessions, import_id, fingerprint=None):
    fingerprint = fingerprint or seen(sessions, import_id).fingerprint
    with sessions() as session:
        approve_import(session, import_id, fingerprint, CLOCK, USER)


def tables(sessions) -> dict:
    with sessions() as session:
        return {
            table.name: sorted((tuple(row) for row in session.execute(select(table))), key=repr)
            for table in Base.metadata.sorted_tables
        }


def job_values(sessions) -> dict:
    with sessions() as session:
        return {
            job.job_id: {c.name: getattr(job, c.name) for c in Job.__table__.columns}
            for job in session.scalars(select(Job))
        }


def history(sessions) -> list[HistoryEntry]:
    with sessions() as session:
        return list(session.scalars(select(HistoryEntry).order_by(HistoryEntry.seq)))


def log(sessions) -> list[ImportLog]:
    with sessions() as session:
        return list(session.scalars(select(ImportLog)))


def flags(sessions) -> set[str]:
    return {job_id for job_id, v in job_values(sessions).items() if v["revision_mismatch_flag"]}


def set_job(sessions, job_id, **values):
    with sessions() as session, session.begin():
        job = session.get(Job, job_id)
        for key, value in values.items():
            setattr(job, key, value)


def changes(before, after) -> dict:
    return {
        (job_id, key): after[job_id][key]
        for job_id in before
        for key in before[job_id]
        if before[job_id][key] != after[job_id][key]
    }


def test_fr18_approval_applies_exactly_the_write_list(sessions, settings):
    import_id = upload(sessions, settings, "valid.xlsx")
    view = seen(sessions, import_id).view
    before, entries = job_values(sessions), len(history(sessions))
    approve(sessions, import_id)

    expected = {(job.job_id, w.field): w.new for job in view.changed for w in job.writes}
    assert changes(before, job_values(sessions)) == expected
    assert expected[("PTS-0002", "weight")] == Decimal("64.5")
    added = history(sessions)[entries:]
    assert {(e.job_id, e.field) for e in added} == set(expected)
    assert {(e.source, e.import_id, e.user, e.time) for e in added} == {
        ("import", import_id, USER, NOW)
    }
    (weight,) = [e for e in added if e.field == "weight"]
    assert (weight.old_value, weight.new_value) == (None, "64.5")
    with sessions() as session:
        assert session.get(PendingImport, import_id).state == APPROVED


def test_fr21_the_log_keeps_the_decision_and_the_view(sessions, settings):
    import_id = upload(sessions, settings, "valid.xlsx")
    approve(sessions, import_id)
    (entry,) = log(sessions)
    assert (entry.import_id, entry.result, entry.user, entry.decided_at) == (
        import_id,
        APPROVED,
        USER,
        NOW,
    )
    assert (entry.file_name, entry.supplier_name) == ("valid.xlsx", "Leverandør Alfa")
    assert (entry.changed_count, entry.rejected_count, entry.warning_count) == (4, 0, 0)
    rows = json.loads(entry.snapshot)["rows"]
    assert [row["job_id"] for row in rows] == [f"PTS-000{n}" for n in range(1, 7)]
    assert rows[0]["labels"] == {"drawing_number": "DEMO-1001", "revision": "A"}
    assert rows[0]["reported_revision"] == "A"
    assert rows[0]["writes"] == [{"field": "inspected", "old": None, "new": "2026-11-23"}]


def test_rejected_rows_are_not_applied(sessions, settings):
    import_id = upload(sessions, settings, "invalid-weight.xlsx")
    before = job_values(sessions)
    approve(sessions, import_id)
    assert changes(before, job_values(sessions)) == {("PTS-0006", "weight"): Decimal("42.5")}
    (entry,) = log(sessions)
    assert entry.rejected_count == 3
    assert json.loads(entry.snapshot)["rows"][1]["rejections"][0]["rule"] == "R8"


def test_fr30_stopped_nei_clears_the_reason_and_keeps_the_comment(sessions, settings, xlsx_files):
    set_job(sessions, "PTS-0005", comment="Sprekk")

    def not_stopped(sheet):
        headers = [cell.value for cell in sheet[1]]
        sheet.cell(row=6, column=headers.index("Stoppet") + 1, value="Nei")

    data = xlsx_files.edit(xlsx_files.example("valid.xlsx"), not_stopped)
    approve(sessions, upload(sessions, settings, "x.xlsx", data))
    job = job_values(sessions)["PTS-0005"]
    assert (job["stopped"], job["stop_reason"]) == (False, None)
    assert job["comment"] is not None


# --- The mismatch flag (FR-24) --------------------------------------------------------------


def test_fr24_another_revision_sets_the_flag(sessions, settings):
    approve(sessions, upload(sessions, settings, "revision-mismatch.xlsx"))
    assert flags(sessions) == {SEEDED_FLAG, "PTS-0008"}


def test_fr24_scenario_an_approved_mismatch_is_cleared_by_a_new_revision(sessions, settings):
    approve(sessions, upload(sessions, settings, "revision-mismatch.xlsx"))
    assert "PTS-0008" in flags(sessions)
    with sessions() as session:
        register_new_revision(session, "PTS-0008", "D", USER)
    assert flags(sessions) == {SEEDED_FLAG}


def test_fr24_the_current_revision_clears_the_flag(sessions, settings):
    set_job(sessions, "PTS-0001", revision_mismatch_flag=True)
    approve(sessions, upload(sessions, settings, "valid.xlsx"))
    assert flags(sessions) == {SEEDED_FLAG}


@pytest.mark.parametrize("flag", [True, False])
@pytest.mark.parametrize("case", ["empty revision", "closed job", "closed by hand", "rejected row"])
def test_fr24_the_flag_is_left(sessions, settings, xlsx_files, case, flag):
    set_job(sessions, "PTS-0001", revision_mismatch_flag=flag)

    def change(sheet):
        headers = [cell.value for cell in sheet[1]]
        revision = sheet.cell(row=2, column=headers.index("Revisjon") + 1)
        if case == "empty revision":
            revision.value = None
        elif case == "rejected row":
            revision.value = "Z"
            sheet.cell(row=2, column=headers.index("Vekt (kg)") + 1, value=0)
        else:
            revision.value = "Z"

    data = xlsx_files.edit(xlsx_files.example("valid.xlsx"), change)
    import_id = upload(sessions, settings, "x.xlsx", data)
    if case == "closed job":
        set_job(sessions, "PTS-0001", delivered_date=date(2026, 11, 26))
    elif case == "closed by hand":
        set_job(sessions, "PTS-0001", closed_by_hand=True)
    before = job_values(sessions)["PTS-0001"]
    approve(sessions, import_id)
    after = job_values(sessions)["PTS-0001"]
    assert after["revision_mismatch_flag"] is flag
    if case != "empty revision":
        assert after == before  # nothing of a closed or rejected row is applied


# --- Refusals: nothing is applied ------------------------------------------------------------


def refused(sessions, import_id, fingerprint, error=AppError):
    before = tables(sessions)
    with pytest.raises(error) as raised:
        approve(sessions, import_id, fingerprint)
    assert tables(sessions) == before
    return raised.value


@pytest.mark.parametrize("change", ["revision", "stage date", "closed"])
def test_ad4_a_change_after_the_view_was_shown_refuses(sessions, settings, change):
    import_id = upload(sessions, settings, "valid.xlsx")
    fingerprint = seen(sessions, import_id).fingerprint
    if change == "revision":
        with sessions() as session:
            register_new_revision(session, "PTS-0006", "D", USER)
    elif change == "stage date":
        set_job(sessions, "PTS-0001", inspected=date(2026, 11, 23))  # as the file
    else:
        set_job(sessions, "PTS-0001", delivered_date=date(2026, 11, 26))
    assert refused(sessions, import_id, fingerprint).code == IMPORT_CHANGED
    approve(sessions, import_id)  # the new view can be approved


def test_fr19_a_newer_export_gives_w9_and_the_import_can_be_approved(sessions, settings):
    import_id = upload(sessions, settings, "valid.xlsx")
    fingerprint = seen(sessions, import_id).fingerprint
    with sessions() as session:
        generate_supplier_file(session, ALFA, settings, CLOCK, USER)
    assert refused(sessions, import_id, fingerprint).code == IMPORT_CHANGED  # W9 is new
    assert [w.result.rule for w in seen(sessions, import_id).view.warnings] == ["W9"]
    approve(sessions, import_id)


def test_fr18_a_decided_import_cannot_be_approved_again(sessions, settings):
    import_id = upload(sessions, settings, "valid.xlsx")
    fingerprint = seen(sessions, import_id).fingerprint
    approve(sessions, import_id)
    assert refused(sessions, import_id, fingerprint).code == IMPORT_DECIDED


@pytest.mark.parametrize("import_id", [0, 999, 2**63])
def test_an_unknown_import_cannot_be_approved(sessions, import_id):
    assert refused(sessions, import_id, "x").code == UNKNOWN_IMPORT


def test_nfr1_a_failure_half_way_applies_nothing(sessions, settings, monkeypatch):
    import_id = upload(sessions, settings, "valid.xlsx")
    fingerprint = seen(sessions, import_id).fingerprint
    real, calls = imports_module.change_job, []

    def fail_on_the_third(*args):
        calls.append(args)
        if len(calls) == 3:
            raise RuntimeError("disk full")
        real(*args)

    monkeypatch.setattr(imports_module, "change_job", fail_on_the_third)
    refused(sessions, import_id, fingerprint, RuntimeError)
    with sessions() as session:
        assert session.get(PendingImport, import_id).state == PENDING


def test_two_approvals_at_once_apply_once(sessions, settings):
    import_id = upload(sessions, settings, "valid.xlsx")
    fingerprint = seen(sessions, import_id).fingerprint
    entries = len(history(sessions))
    start, outcomes = threading.Barrier(2), []

    def run():
        start.wait()
        try:
            approve(sessions, import_id, fingerprint)
            outcomes.append("approved")
        except AppError as error:
            outcomes.append(error.code)

    threads = [threading.Thread(target=run) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(outcomes) == ["approved", IMPORT_DECIDED]
    assert len(history(sessions)) == entries + 7
    assert len(log(sessions)) == 1


def test_f5_reused_export_is_refused_after_a_real_approval(sessions, settings):
    approve(sessions, upload(sessions, settings, "reused-export.xlsx"))
    with pytest.raises(FileRejected) as raised:
        upload(sessions, settings, "reused-export.xlsx")
    assert [p.code for p in raised.value.problems] == [EXPORT_ALREADY_APPROVED]


def snapshot_of(sessions) -> dict:
    (entry,) = log(sessions)
    return json.loads(entry.snapshot)


def test_fr21_the_log_columns_and_warning_count(sessions, settings):
    import_id = upload(sessions, settings, "delay.xlsx")
    fingerprint = seen(sessions, import_id).fingerprint
    later = datetime(2026, 11, 28, 8, 0)
    with sessions() as session:
        approve_import(session, import_id, fingerprint, Clock(DEMO_TODAY, later), USER)
    (entry,) = log(sessions)
    assert (entry.uploaded_at, entry.decided_at) == (NOW, later)
    assert entry.export_id == "EXP-20261120-0003"
    assert entry.warning_count == 1
    kept = snapshot_of(sessions)
    assert kept["counts"] == {"changed": 1, "unchanged": 5, "rejected": 0, "warnings": 1}
    assert kept["rows"][2]["warnings"] == [
        {
            "rule": "W11",
            "code": "delayed",
            "values": {"expected": {"date": "2026-12-22"}, "due": {"date": "2026-12-18"}},
        }
    ]


def test_ad3_the_snapshot_keeps_cell_values_and_ignored_reasons(sessions, settings, xlsx_files):
    def add_a_reason(sheet):
        headers = [cell.value for cell in sheet[1]]
        sheet.cell(row=3, column=headers.index("Årsak til stopp") + 1, value="Tegningsfeil")

    data = xlsx_files.edit(xlsx_files.example("locked-field-changed.xlsx"), add_a_reason)
    approve(sessions, upload(sessions, settings, "x.xlsx", data))
    rows = snapshot_of(sessions)["rows"]
    assert rows[0]["warnings"][0] == {
        "rule": "W10",
        "code": "locked_changed",
        "values": {
            "field": "room",
            "exported": "0101",
            "value": {"kind": "text", "value": "0102"},
        },
    }
    assert (rows[1]["ignored_stop_reason"], rows[1]["closed"]) == (True, False)


def test_an_import_with_an_unknown_job_can_be_approved(sessions, settings):
    before = job_values(sessions)
    approve(sessions, upload(sessions, settings, "unknown-job.xlsx"))
    assert job_values(sessions) == before
    rows = snapshot_of(sessions)["rows"]
    assert rows[5]["job_id"] == "PTS-9999" and rows[5]["labels"] == {}


def test_an_import_with_every_row_rejected_can_be_approved(sessions, settings, xlsx_files):
    data = xlsx_files.workbook([xlsx_files.job_row("PTS-0007", weight=0)])
    before, entries = job_values(sessions), len(history(sessions))
    import_id = upload(sessions, settings, "x.xlsx", data)
    approve(sessions, import_id)
    assert job_values(sessions) == before and len(history(sessions)) == entries
    (entry,) = log(sessions)
    assert (entry.changed_count, entry.rejected_count) == (0, 1)
    # A rejected row naming an existing job still carries its labels.
    assert snapshot_of(sessions)["rows"][0]["labels"]["drawing_number"] == "DEMO-1004"


def test_fr21_a_rejection_is_logged_and_changes_no_job(sessions, settings):
    import_id = upload(sessions, settings, "delay.xlsx")
    before, entries = job_values(sessions), len(history(sessions))
    view = seen(sessions, import_id).view
    with sessions() as session:
        reject_import(session, import_id, CLOCK, USER)
    assert job_values(sessions) == before and len(history(sessions)) == entries
    (entry,) = log(sessions)
    assert (entry.result, entry.user, entry.decided_at) == ("rejected", USER, NOW)
    assert entry.changed_count == 0
    assert (entry.rejected_count, entry.warning_count) == (view.rejected_count, view.warning_count)
    assert snapshot_of(sessions)["counts"]["changed"] == view.changed_count > 0
    with sessions() as session:
        assert session.get(PendingImport, import_id).state == "rejected"

"""FR-10, AD-5, AD-7: new-revision marks in the supplier file, cleared by the export."""

from datetime import date

import pytest
from openpyxl import load_workbook
from sqlalchemy import event, func, select

from pts.clock import Clock
from pts.db.tables import ExportRow, HistoryEntry, Job
from pts.domain.fields import FILE_FIELDS
from pts.services.errors import AppError
from pts.services.exports import EXPORT_FAILED, generate_supplier_file
from pts.services.jobs import create_job, register_new_revision
from pts.services.seed import ALFA, BETA, init_database

USER = "Planlegger (demo)"
CLOCK = Clock(date(2026, 12, 13))
HEADERS = [spec.label for spec in FILE_FIELDS]
NEW_REVISION_FILL, DARK_RED, GREY = "F8CBAD", "9C0006", "E7E6E6"


@pytest.fixture
def sessions(settings):
    sessions = init_database(settings)
    yield sessions
    sessions.kw["bind"].dispose()


def add_job(sessions, supplier=ALFA, room="0101", marked=False) -> str:
    data = {
        "room": room,
        "area": "Område A",
        "drawing_number": f"DEMO-{room}",
        "revision": "A",
        "supplier": str(supplier),
        "due_date": "09.12.2026",
    }
    with sessions() as session:
        job_id = create_job(session, data, USER)
        if marked:
            assert register_new_revision(session, job_id, "B", USER)
    return job_id


def generate(sessions, settings, supplier=ALFA):
    with sessions() as session:
        return generate_supplier_file(session, supplier, settings, CLOCK, USER)


def marks(sessions) -> dict[str, bool]:
    with sessions() as session:
        return dict(session.execute(select(Job.job_id, Job.new_revision_mark)).all())


def file_rows(settings, export_id) -> dict[str, dict]:
    """Jobb-ID -> cells by header label."""
    sheet = load_workbook(settings.export_dir / f"{export_id}.xlsx")["Jobber"]
    rows = (dict(zip(HEADERS, row, strict=True)) for row in sheet.iter_rows(min_row=2))
    return {row["Jobb-ID"].value: row for row in rows}


def stored_note(sessions, export_id, job_id):
    with sessions() as session:
        return session.scalar(
            select(ExportRow.value).where(
                ExportRow.export_id == export_id,
                ExportRow.job_id == job_id,
                ExportRow.field == "revision_note",
            )
        )


def test_fr10_marked_job_is_highlighted_and_noted_in_file_and_export(sessions, settings):
    job_id = add_job(sessions, marked=True)
    result = generate(sessions, settings)
    cells = file_rows(settings, result.export_id)[job_id]
    assert cells["Revisjon"].value == "B"
    assert cells["Revisjonsmerknad"].value == "NY REVISJON"
    for label in ("Revisjon", "Revisjonsmerknad"):
        cell = cells[label]
        assert cell.fill.fgColor.rgb[-6:] == NEW_REVISION_FILL, label
        assert (cell.font.bold, cell.font.color.rgb[-6:]) == (True, DARK_RED), label
        assert cell.protection.locked, label
    assert stored_note(sessions, result.export_id, job_id) == "NY REVISJON"


def test_fr10_unmarked_job_has_an_empty_note_and_the_locked_style(sessions, settings):
    job_id = add_job(sessions)
    result = generate(sessions, settings)
    cells = file_rows(settings, result.export_id)[job_id]
    assert cells["Revisjonsmerknad"].value is None
    for label in ("Revisjon", "Revisjonsmerknad"):
        cell = cells[label]
        assert cell.fill.fgColor.rgb[-6:] == GREY, label
        assert not cell.font.bold, label
        assert cell.protection.locked, label
    assert stored_note(sessions, result.export_id, job_id) is None


def test_fr10_export_clears_the_mark_on_every_job_in_the_file(sessions, settings):
    in_file = [add_job(sessions, marked=True), add_job(sessions, room="0102", marked=True)]
    unmarked = add_job(sessions, room="0103")
    generate(sessions, settings)
    assert marks(sessions) == dict.fromkeys([*in_file, unmarked], False)
    # The next file has no note: the mark was cleared.
    again = generate(sessions, settings)
    notes = {
        job: cells["Revisjonsmerknad"].value
        for job, cells in file_rows(settings, again.export_id).items()
    }
    assert notes == dict.fromkeys([*in_file, unmarked], None)


def test_fr10_clearing_the_mark_writes_no_history_and_leaves_the_mismatch_flag(sessions, settings):
    job_id = add_job(sessions, marked=True)
    with sessions.begin() as session:
        session.get(Job, job_id).revision_mismatch_flag = True
    generate(sessions, settings)
    with sessions() as session:
        job = session.get(Job, job_id)
        assert (job.new_revision_mark, job.revision_mismatch_flag) == (False, True)
        assert session.scalar(select(func.count()).select_from(HistoryEntry)) == 0


def test_fr10_file_for_another_supplier_keeps_the_mark(sessions, settings):
    alfa = add_job(sessions, ALFA, marked=True)
    beta = add_job(sessions, BETA, room="0201", marked=True)
    generate(sessions, settings, ALFA)
    assert marks(sessions) == {alfa: False, beta: True}


def test_ad5_failed_export_clears_no_mark(sessions, settings):
    job_id = add_job(sessions, marked=True)

    def failing_commit(session):
        raise RuntimeError("commit failed")

    with sessions() as session:
        event.listen(session, "before_commit", failing_commit)
        with pytest.raises(AppError) as raised:
            generate_supplier_file(session, ALFA, settings, CLOCK, USER)
    assert raised.value.code == EXPORT_FAILED
    assert marks(sessions) == {job_id: True}
    assert list(settings.export_dir.iterdir()) == []


def test_fr10_closed_job_of_the_same_supplier_is_not_in_the_file_and_keeps_its_mark(
    sessions, settings
):
    open_job = add_job(sessions, marked=True)
    closed = add_job(sessions, room="0102", marked=True)
    with sessions.begin() as session:
        session.get(Job, closed).closed_by_hand = True
    result = generate(sessions, settings)
    assert list(file_rows(settings, result.export_id)) == [open_job]
    assert marks(sessions) == {open_job: False, closed: True}


def test_fr10_new_revision_after_an_export_marks_the_job_again(sessions, settings):
    job_id = add_job(sessions, marked=True)
    generate(sessions, settings)
    assert marks(sessions) == {job_id: False}
    with sessions() as session:
        assert register_new_revision(session, job_id, "C", USER)
    assert marks(sessions) == {job_id: True}
    result = generate(sessions, settings)
    cells = file_rows(settings, result.export_id)[job_id]
    assert (cells["Revisjon"].value, cells["Revisjonsmerknad"].value) == ("C", "NY REVISJON")
    assert marks(sessions) == {job_id: False}

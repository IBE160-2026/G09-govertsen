"""Story 9.1: close and reopen by hand (FR-29b, AD-15)."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

import pts.services.jobs as jobs_module
from pts.db.tables import HistoryEntry, Job
from pts.services.errors import AppError
from pts.services.exports import generate_supplier_file
from pts.services.jobs import JOB_CLOSED, close_job, register_delivery
from pts.services.seed import ALFA, DEMO_TODAY, reset_database
from pts.web.app import create_app

ORIGIN = "http://127.0.0.1"
TESTDATA = Path(__file__).resolve().parents[2] / "testdata"


@pytest.fixture
def app(settings):
    reset_database(settings)
    app = create_app(settings)
    yield app
    app.state.sessions.kw["bind"].dispose()


@pytest.fixture
def client(app):
    with TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN}) as client:
        yield client


def job(app, job_id="PTS-0001"):
    with app.state.sessions() as session:
        stored = session.get(Job, job_id)
        entries = session.scalars(
            select(HistoryEntry).where(HistoryEntry.job_id == job_id).order_by(HistoryEntry.seq)
        ).all()
        return (
            (stored.delivered_date, stored.closed_by_hand, stored.material, stored.welded),
            [(e.source, e.field, e.old_value, e.new_value, e.user) for e in entries],
        )


def test_fr29b_close_leaves_files_and_progress_with_history(client, app, settings):
    html = client.post("/jobber/PTS-0001/lukk").text
    assert "Jobb PTS-0001 er lukket." in html and "Lukket uten levering" in html
    assert "Gjenåpne jobb" in html and "Registrer levert" not in html
    (delivered, by_hand, *_), entries = job(app)
    assert (delivered, by_hand) == (None, True)
    assert entries == [("close", "closed_by_hand", "false", "true", "Planlegger (demo)")]
    assert "PTS-0001" not in client.get("/jobber").text
    assert "Lukket" in client.get("/jobber?lukkede=1").text
    assert "av 16" in client.get("/oversikt").text
    with app.state.sessions() as session:
        export = generate_supplier_file(session, ALFA, settings, app.state.clock, "Test")
    assert export.job_count == 5


def test_fr29b_reopen_a_job_closed_by_hand_keeps_the_stage_dates(client, app):
    before = job(app)[0]
    client.post("/jobber/PTS-0001/lukk")
    html = client.post("/jobber/PTS-0001/gjenapne").text
    assert "Jobb PTS-0001 er gjenåpnet." in html and "Lukk jobb" in html
    after, entries = job(app)
    assert after == before
    assert entries[-1][:4] == ("reopen", "closed_by_hand", "true", "false")
    assert "Gjenåpnet" in html


def test_fr29b_reopen_a_delivered_job_clears_the_delivered_date(client, app):
    before = job(app)[0]
    client.post("/jobber/PTS-0001/levert", data={"delivered_date": f"{DEMO_TODAY:%d.%m.%Y}"})
    client.post("/jobber/PTS-0001/gjenapne")
    after, entries = job(app)
    assert after == before
    assert entries[-1][:4] == ("reopen", "delivered_date", DEMO_TODAY.isoformat(), None)


def test_fr29b_a_second_close_or_reopen_stores_nothing(client, app):
    assert "Den er allerede åpen." in client.post("/jobber/PTS-0001/gjenapne").text
    client.post("/jobber/PTS-0001/lukk")
    assert "Den er allerede lukket." in client.post("/jobber/PTS-0001/lukk").text
    assert len(job(app)[1]) == 1
    assert client.post("/jobber/PTS-9999/lukk").status_code == 404
    assert client.post("/jobber/PTS-9999/gjenapne").status_code == 404


def test_fr29b_a_job_closed_by_hand_gets_no_delivery_or_revision(client, app):
    assert "Levert dato fjernes" not in client.post("/jobber/PTS-0001/lukk").text
    day = f"{DEMO_TODAY:%d.%m.%Y}"
    refused = client.post("/jobber/PTS-0001/levert", data={"delivered_date": day}).text
    assert "allerede lukket" in refused
    client.post("/jobber/PTS-0001/ny-revisjon", data={"revision": "Z"})
    with app.state.sessions() as session:
        stored = session.get(Job, "PTS-0001")
        assert (stored.delivered_date, stored.revision) == (None, "A")
    assert len(job(app)[1]) == 1
    report = client.get("/rapport").text
    assert "av 16" in report and "av 17" not in report


def test_fr29b_a_close_that_wins_against_a_delivery_is_kept(app, monkeypatch):
    real = jobs_module.validate_delivery_date

    def close_first(raw, today):
        with app.state.sessions() as other:
            close_job(other, "PTS-0001", app.state.clock, "Test")
        return real(raw, today)

    monkeypatch.setattr(jobs_module, "validate_delivery_date", close_first)
    with app.state.sessions() as session, pytest.raises(AppError) as refused:
        register_delivery(session, "PTS-0001", "27.11.2026", app.state.clock, "Test")
    assert refused.value.code == JOB_CLOSED
    assert job(app)[0][:2] == (None, True)


def pending(client):
    data = (TESTDATA / "valid.xlsx").read_bytes()
    html = client.post("/importer", files={"fil": ("valid.xlsx", data)}).text
    return re.search(r'name="fingerprint" value="([0-9a-f]+)"', html)[1]


def test_fr29b_closing_after_the_view_stops_the_approval(client, app):
    seen = pending(client)
    client.post("/jobber/PTS-0001/lukk")
    html = client.post("/importer/1/godkjenn", data={"fingerprint": seen}).text
    assert "Importen er godkjent" not in html
    assert job(app)[1][-1][0] == "close"


def test_fr29b_the_row_of_a_reopened_job_is_applied(client, app):
    client.post("/jobber/PTS-0001/lukk")
    client.post("/jobber/PTS-0001/gjenapne")
    client.post("/importer/1/godkjenn", data={"fingerprint": pending(client)})
    assert job(app)[1][-1][0] == "import"

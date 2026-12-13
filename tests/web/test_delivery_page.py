"""Story 6.2: registering a delivery (FR-29a)."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from pts.db.tables import ExportRow, HistoryEntry, Job
from pts.services.exports import generate_supplier_file
from pts.services.seed import ALFA, DEMO_TODAY, reset_database
from pts.web.app import create_app

TESTDATA = Path(__file__).resolve().parents[2] / "testdata"
ORIGIN = "http://127.0.0.1"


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


def deliver(client, job_id="PTS-0001", date=f"{DEMO_TODAY:%d.%m.%Y}"):
    data = {"delivered_date": date}
    return client.post(f"/jobber/{job_id}/levert", data=data, follow_redirects=False)


def stored(app, job_id="PTS-0001"):
    with app.state.sessions() as session:
        entries = session.scalars(select(HistoryEntry).where(HistoryEntry.job_id == job_id)).all()
        return session.get(Job, job_id).delivered_date, entries


def test_fr29a_the_dialog_suggests_today_and_names_missing_stages(client):
    html = client.get("/jobber/PTS-0001").text
    assert "Registrere PTS-0001 som levert?" in html
    assert re.search(r"data-closes autofocus>Avbryt<", html)
    assert re.search(r'name="delivered_date" type="text" value="\d\d\.\d\d\.\d{4}"', html)
    missing = re.search(r'id="deliver-missing">([^<]+)<', html).group(1)
    assert "Kontrollert" in missing and "Material" not in missing


def test_fr29a_delivery_closes_the_job_with_history(client, app):
    response = deliver(client)
    assert response.status_code == 303
    html = client.get(response.headers["location"]).text
    assert "Jobb PTS-0001 er registrert som levert." in html and "Registrer levert" not in html
    delivered, entries = stored(app)
    assert delivered == DEMO_TODAY
    (entry,) = entries
    assert (entry.source, entry.field, entry.user) == (
        "delivery",
        "delivered_date",
        "Planlegger (demo)",
    )
    assert f"Levert {DEMO_TODAY:%d.%m.%Y}" in client.get("/jobber?lukkede=1").text


@pytest.mark.parametrize("date", ["", "i går", "31.12.2999"])
def test_fr29a_a_bad_date_is_refused(client, app, date):
    html = client.post("/jobber/PTS-0001/levert", data={"delivered_date": date}).text
    assert "Leveringen ble ikke lagret." in html and 'role="alert"' in html
    assert 'aria-invalid="true" aria-describedby="delivered-hint delivered-error"' in html
    assert stored(app) == (None, [])


def test_a_closed_or_unknown_job_cannot_be_delivered(client, app):
    deliver(client)
    again = deliver(client)
    assert "Jobben er allerede lukket." in again.text and len(stored(app)[1]) == 1
    assert deliver(client, "PTS-9999").status_code == 404


def test_fr29a_the_next_supplier_file_leaves_the_job_out(client, app, settings):
    deliver(client)
    with app.state.sessions() as session:
        export = generate_supplier_file(session, ALFA, settings, app.state.clock, "Test")
    with app.state.sessions() as session:
        held = set(
            session.scalars(select(ExportRow.job_id).where(ExportRow.export_id == export.export_id))
        )
    assert "PTS-0001" not in held and "PTS-0002" in held


def test_fr29a_the_row_of_a_closed_job_is_shown_and_never_applied(client, app):
    files = {"fil": ("valid.xlsx", (TESTDATA / "valid.xlsx").read_bytes())}
    url = client.post("/importer", files=files, follow_redirects=False).headers["location"]
    url = url.split("?")[0]
    deliver(client)
    html = client.get(url).text
    assert re.search(r"PTS-0001</a></strong> Jobben er lukket\.", html)
    seen = re.search(r'name="fingerprint" value="([0-9a-f]+)"', html).group(1)
    client.post(f"{url}/godkjenn", data={"fingerprint": seen})
    with app.state.sessions() as session:
        assert session.get(Job, "PTS-0001").inspected is None
        assert session.get(Job, "PTS-0002").welded is not None
    logged = client.get(url.replace("/importer/", "/importlogg/")).text
    assert "Jobben er lukket." in logged


def test_a_delivered_job_has_no_active_stage_and_no_new_revision(client, app):
    assert 'aria-describedby="deliver-missing"' in client.get("/jobber/PTS-0001").text
    deliver(client)
    html = client.get("/jobber/PTS-0001").text
    assert "Aktivt trinn" not in html and "ny-revisjon" not in html
    assert "Klar for kontroll" not in html
    response = client.post("/jobber/PTS-0001/ny-revisjon", data={"revision": "Z"})
    assert "Jobben er allerede lukket." in response.text
    with app.state.sessions() as session:
        job = session.get(Job, "PTS-0001")
        assert (job.revision, job.new_revision_mark) == ("A", False)


def test_fr29a_a_rejected_row_of_a_closed_job_also_says_closed(client):
    name = "invalid-weight.xlsx"
    files = {"fil": (name, (TESTDATA / name).read_bytes())}
    url = client.post("/importer", files=files, follow_redirects=False).headers["location"]
    deliver(client, "PTS-0002")
    html = client.get(url.split("?")[0]).text
    assert re.search(r"PTS-0002</a></strong> Jobben er lukket\.", html)
    assert "lukket jobb" in html and "R8" in html
    assert "Alle jobbene i fila har endringer." not in html

"""Story 6.1: editing a job (FR-2)."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from pts.db.tables import HistoryEntry, Job
from pts.services.seed import reset_database
from pts.web.app import create_app

TESTDATA = Path(__file__).resolve().parents[2] / "testdata"
ORIGIN = "http://127.0.0.1"
CHANGE = {
    "room": "0900",
    "area": "",
    "drawing_number": "DEMO-9001",
    "supplier": "2",
    "due_date": "01.03.2027",
}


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


def stored(app, job_id="PTS-0001"):
    with app.state.sessions() as session:
        job = session.get(Job, job_id)
        count = session.scalar(select(func.count()).select_from(HistoryEntry))
        return {c.name: getattr(job, c.name) for c in Job.__table__.columns}, count


def test_fr2_the_form_is_filled_and_saving_changes_only_its_fields(client, app):
    assert 'href="/jobber/PTS-0001/rediger"' in client.get("/jobber/PTS-0001").text
    form = client.get("/jobber/PTS-0001/rediger").text
    assert 'value="DEMO-1001"' in form and 'value="04.12.2026"' in form
    assert 'name="revision"' not in form
    before, entries = stored(app)
    response = client.post("/jobber/PTS-0001/rediger", data=CHANGE, follow_redirects=False)
    assert response.status_code == 303
    assert "Jobben er oppdatert." in client.get(response.headers["location"]).text
    after, entries_after = stored(app)
    assert {key for key in after if after[key] != before[key]} == {
        "room",
        "area",
        "drawing_number",
        "supplier_id",
        "due_date",
    }
    assert after["area"] is None and entries_after == entries


def test_fr2_invalid_input_stores_nothing(client, app):
    before = stored(app)
    bad = CHANGE | {"room": "", "due_date": "i morgen", "supplier": "99"}
    html = client.post("/jobber/PTS-0001/rediger", data=bad).text
    assert "Jobben ble ikke lagret." in html and 'aria-invalid="true"' in html
    assert stored(app) == before


def test_fr2_a_new_supplier_rejects_the_row_of_a_pending_import(client):
    files = {"fil": ("valid.xlsx", (TESTDATA / "valid.xlsx").read_bytes())}
    url = client.post("/importer", files=files, follow_redirects=False).headers["location"]
    client.post("/jobber/PTS-0001/rediger", data=CHANGE)
    html = client.get(url).text
    assert 'class="rule-tag">R6<' in html


def test_an_unknown_job_is_not_found(client):
    assert client.get("/jobber/PTS-9999/rediger").status_code == 404
    assert client.post("/jobber/PTS-9999/rediger", data=CHANGE).status_code == 404


def test_fr2_saving_the_prefilled_form_unchanged_changes_nothing(client, app):
    form = client.get("/jobber/PTS-0001/rediger").text
    values = dict(
        re.findall(r'<input id="field-\w+" name="(\w+)" type="text" value="([^"]*)"', form)
    )
    values["supplier"] = re.search(r'<option value="(\d+)" selected>', form).group(1)
    assert values == {
        "room": "0101",
        "area": "Område A",
        "drawing_number": "DEMO-1001",
        "supplier": "1",
        "due_date": "04.12.2026",
    }
    before = stored(app)
    client.post("/jobber/PTS-0001/rediger", data=values)
    assert stored(app) == before

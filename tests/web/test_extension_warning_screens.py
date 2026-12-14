"""Story 7.2: W12 to W15 on screen, and no approval with a conflict field (FR-14b)."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pts.db.tables import Job
from pts.services.seed import reset_database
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


def upload(client, name: str) -> str:
    files = {"fil": (name, (TESTDATA / name).read_bytes())}
    return client.post("/importer", files=files).text


def by_hand(client, job_id: str, **change) -> str:
    url = f"/jobber/{job_id}/oppdater"
    seen = re.search(r'name="seen" value="(\d+)"', client.get(url).text)[1]
    return client.post(url, data={"seen": seen, **change}).text


def approve(client, html: str) -> str:
    seen = re.search(r'name="fingerprint" value="([0-9a-f]+)"', html)
    sent = {"fingerprint": seen[1] if seen else "0"}
    return client.post("/importer/1/godkjenn", data=sent).text


def test_w12_shows_for_all_four_cases_and_the_log_keeps_them(client):
    html = upload(client, "stage-out-of-order.xlsx")
    for message in (
        "Sandblåst har dato, men Kontrollert mangler.",
        "Sveiset 01.12.2026 er fram i tid.",
        "Sandblåst 12.11.2026 blir fjernet av fila.",
        "Sveiset 02.11.2026 er før Material 04.11.2026.",
    ):
        assert message in html
    approve(client, html)
    assert "blir fjernet av fila" in client.get("/importlogg/1").text


def test_w13_names_the_missing_job_and_leaves_it_unchanged(client, app):
    html = upload(client, "missing-job.xlsx")
    assert "W13" in html and "Jobben mangler i fila." in html
    approve(client, html)
    assert "Jobben mangler i fila." in client.get("/importlogg/1").text
    with app.state.sessions() as session:
        assert session.get(Job, "PTS-0005").welded is None


def test_w13_is_not_given_for_a_closed_job(client):
    client.post("/jobber/PTS-0005/lukk")
    assert "Jobben mangler i fila." not in upload(client, "missing-job.xlsx")


def test_w15_on_a_conflict_field_stops_approval(client, app):
    # valid.xlsx sets Kontrollert 23.11 on PTS-0001; by hand it is 20.11 after the export.
    by_hand(client, "PTS-0001", inspected="20.11.2026")
    html = upload(client, "valid.xlsx")
    assert "W15" in html and "Kontrollert: PTS har «20.11.2026» (manuell oppdatering " in html
    assert "fila har «23.11.2026»" in html
    assert "Den kan ikke godkjennes før" in html and "/importer/1/godkjenn" not in html
    assert "kan ikke godkjennes" in approve(client, html)
    with app.state.sessions() as session:
        assert str(session.get(Job, "PTS-0001").inspected) == "2026-11-20"


def test_w15_on_a_kept_value_is_information_only(client, app):
    by_hand(client, "PTS-0005", inspected="20.11.2026")
    html = upload(client, "valid.xlsx")
    assert "fila har «tom»" in html
    assert "/importer/1/godkjenn" in html
    approve(client, html)
    with app.state.sessions() as session:
        assert str(session.get(Job, "PTS-0005").inspected) == "2026-11-20"


def test_w12_after_a_manual_update_that_breaks_the_order(client, app):
    html = by_hand(client, "PTS-0006", welded="20.11.2026")
    assert "Jobben er oppdatert" in html
    assert "W12: Sveiset har dato, men Material mangler." in html
    with app.state.sessions() as session:
        assert str(session.get(Job, "PTS-0006").welded) == "2026-11-20"

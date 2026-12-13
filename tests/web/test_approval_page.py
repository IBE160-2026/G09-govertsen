"""Story 4.2: approving from the change view (FR-18, AD-4, NFR-1)."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import pts.web.app as app_module
from pts.services.exports import generate_supplier_file
from pts.services.jobs import register_new_revision
from pts.services.seed import ALFA, reset_database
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


def upload(client, name="valid.xlsx") -> str:
    files = {"fil": (name, (TESTDATA / name).read_bytes())}
    response = client.post("/importer", files=files, follow_redirects=False)
    return response.headers["location"].split("?")[0]


def fingerprint(html: str) -> str:
    return re.search(r'name="fingerprint" value="([0-9a-f]+)"', html).group(1)


def approve(client, url, seen):
    return client.post(f"{url}/godkjenn", data={"fingerprint": seen}, follow_redirects=False)


def new_export(app, settings):
    with app.state.sessions() as session:
        generate_supplier_file(session, ALFA, settings, app.state.clock, "Test")


def test_the_button_and_dialog(client):
    html = client.get(upload(client, "invalid-weight.xlsx")).text
    assert html.index('id="decision"') > html.index('id="unchanged"')  # at the bottom
    assert "Godkjenne importen?" in html and "3 rader importeres ikke." in html
    assert re.search(r"data-closes autofocus>Avbryt<", html)
    assert html.count("autofocus") == 1  # nothing outside the dialog is pre-focused
    assert "/static/decision.js?v=" in html


def test_approve_shows_a_focused_status_with_a_link(client):
    url = upload(client)
    response = approve(client, url, fingerprint(client.get(url).text))
    assert (response.status_code, response.headers["location"]) == (303, f"{url}/vedtak")
    html = client.get(f"{url}/vedtak").text
    assert re.search(r'role="status" tabindex="-1" autofocus>[^<]*er godkjent', html)
    assert "4 jobber ble endret. 0 rader ble ikke importert." in html
    assert 'href="/importer">Til Importer<' in html
    assert client.get(url).status_code == 404
    assert "valid.xlsx" not in client.get("/importer").text


def test_a_second_post_shows_the_stored_decision(client):
    url = upload(client)
    seen = fingerprint(client.get(url).text)
    approve(client, url, seen)
    again = approve(client, url, seen)
    assert (again.status_code, again.headers["location"]) == (303, f"{url}/vedtak")


def test_changed_data_shows_the_new_view_with_an_alert(client, app):
    url = upload(client)
    seen = fingerprint(client.get(url).text)
    with app.state.sessions() as session:
        register_new_revision(session, "PTS-0006", "D", "Test")
    response = approve(client, url, seen)
    assert response.status_code == 200
    assert "dataene i PTS er endret" in response.text and "Ingenting er lagret" in response.text
    assert fingerprint(response.text) != seen


def test_an_older_export_disables_the_button(client, app, settings):
    url = upload(client)
    seen = fingerprint(client.get(url).text)
    new_export(app, settings)
    html = client.get(url).text
    assert re.search(r'data-opens="approve-dialog" disabled', html)
    assert "F5: " in html and 'id="approve-dialog"' not in html
    response = approve(client, url, seen)
    assert "Importen ble ikke godkjent. Ingenting er lagret." in response.text


def test_an_unexpected_failure_says_nothing_is_saved(client, monkeypatch):
    url = upload(client)
    seen = fingerprint(client.get(url).text)

    def fail(*args):
        raise RuntimeError("database is locked")

    monkeypatch.setattr(app_module, "approve_import", fail)
    response = approve(client, url, seen)
    assert response.status_code == 500
    assert "Godkjenningen mislyktes. Ingenting er lagret." in response.text


def test_unknown_imports_are_not_found(client):
    assert approve(client, "/importer/999", "x").status_code == 404
    assert client.get("/importer/999/vedtak").status_code == 404
    assert client.get(f"/importer/{2**63}/vedtak").status_code == 404

"""Story 4.2: approving from the change view (FR-18, AD-4, NFR-1)."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import pts.services.imports as imports_module
import pts.web.app as app_module
from pts.services.exports import generate_supplier_file
from pts.services.jobs import register_new_revision
from pts.services.seed import ALFA, reset_database
from pts.web.app import create_app

TESTDATA = Path(__file__).resolve().parents[2] / "testdata"
ORIGIN = "http://127.0.0.1"
ALERT = '<div class="alert" role="alert" tabindex="-1" autofocus>'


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
    # The only autofocus is Avbryt in each of the two dialogs: nothing else is pre-focused.
    assert html.count("autofocus") == html.count("data-closes autofocus") == 2
    assert re.search(r'data-opens="approve-dialog" disabled>', html)  # until the script runs
    assert "<noscript>" in html
    assert "/static/decision.js?v=" in html


def test_approve_shows_a_focused_status_with_a_link(client):
    url = upload(client)
    response = approve(client, url, fingerprint(client.get(url).text))
    assert (response.status_code, response.headers["location"]) == (303, f"{url}/vedtak")
    html = client.get(f"{url}/vedtak").text
    assert re.search(r'role="status" tabindex="-1" autofocus>[^<]*er godkjent', html)
    assert "4 jobber ble endret. 0 rader ble ikke importert." in html
    assert 'href="/oversikt">Til Oversikt<' in html
    # The change view of a decided import leads to the stored decision.
    gone = client.get(url, follow_redirects=False)
    assert (gone.status_code, gone.headers["location"]) == (303, f"{url}/vedtak")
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
    assert ALERT in response.text
    assert "dataene i PTS er endret" in response.text and "Ingenting er lagret" in response.text
    assert fingerprint(response.text) != seen


def test_fr19_an_export_approved_meanwhile_disables_the_button(client, app, settings):
    url, other = upload(client), upload(client)
    seen = fingerprint(client.get(other).text)
    approve(client, url, fingerprint(client.get(url).text))
    html = client.get(other).text
    assert re.search(r'data-opens="approve-dialog" disabled', html)
    assert "F5: " in html and 'id="approve-dialog"' not in html
    response = approve(client, other, seen)
    assert "Importen ble ikke godkjent. Ingenting er lagret." in response.text


def test_a_failure_half_way_is_logged_and_saves_nothing(client, monkeypatch, caplog):
    url = upload(client)
    seen = fingerprint(client.get(url).text)

    def fail(*args):
        raise RuntimeError("disk full")

    monkeypatch.setattr(imports_module, "change_job", fail)
    response = approve(client, url, seen)
    assert response.status_code == 500 and ALERT in response.text
    assert "Godkjenningen mislyktes. Ingenting er lagret." in response.text
    assert "could not be decided" in caplog.text
    assert "valid.xlsx" in client.get("/importer").text  # still pending


def test_a_failure_when_the_view_cannot_be_built_either(client, monkeypatch):
    url = upload(client)
    seen = fingerprint(client.get(url).text)

    def fail(*args):
        raise RuntimeError("database gone")

    monkeypatch.setattr(app_module, "approve_import", fail)
    monkeypatch.setattr(app_module, "get_change_view", fail)
    response = approve(client, url, seen)
    assert response.status_code == 500
    assert "Godkjenningen mislyktes. Ingenting er lagret." in response.text


def test_a_failure_after_another_request_approved_shows_the_decision(client, monkeypatch):
    url = upload(client)
    seen = fingerprint(client.get(url).text)
    approve(client, url, seen)

    def locked(*args):
        raise RuntimeError("database is locked")

    monkeypatch.setattr(app_module, "approve_import", locked)
    response = approve(client, url, seen)
    assert (response.status_code, response.headers["location"]) == (303, f"{url}/vedtak")


def test_unknown_imports_are_not_found(client):
    assert approve(client, "/importer/999", "x").status_code == 404
    assert client.get("/importer/999/vedtak").status_code == 404
    assert client.get(f"/importer/{2**63}/vedtak").status_code == 404


def reject(client, url):
    return client.post(f"{url}/avvis", follow_redirects=False)


def test_rejecting_changes_nothing_and_cannot_be_decided_again(client):
    url = upload(client)
    seen = fingerprint(client.get(url).text)
    jobs_before = client.get("/jobber/PTS-0001").text
    response = reject(client, url)
    assert (response.status_code, response.headers["location"]) == (303, f"{url}/vedtak")
    html = client.get(f"{url}/vedtak").text
    assert "Importen er avvist" in html and "Ingenting er endret i PTS." in html
    assert client.get("/jobber/PTS-0001").text == jobs_before
    for again in (reject(client, url), approve(client, url, seen)):
        assert again.headers["location"] == f"{url}/vedtak"
    assert upload(client) != url  # the same export can be uploaded again


def test_an_older_export_can_be_rejected(client, app, settings):
    url = upload(client)
    new_export(app, settings)
    html = client.get(url).text
    assert 'id="reject-dialog"' in html and "Ja, avvis" in html
    assert 'data-opens="reject-dialog"' in html and f'action="{url}/avvis"' in html
    assert reject(client, url).status_code == 303


def test_a_failed_rejection_keeps_the_import_pending(client, monkeypatch):
    url = upload(client)

    real = imports_module._log_decision

    def fail(session, *args):  # after the log entry is written, before the commit
        real(session, *args)
        session.flush()
        raise RuntimeError("disk full")

    monkeypatch.setattr(imports_module, "_log_decision", fail)
    response = reject(client, url)
    assert response.status_code == 500 and ALERT in response.text
    assert "Avvisningen mislyktes. Ingenting er lagret." in response.text
    assert "valid.xlsx" in client.get("/importer").text
    assert client.get(f"{url}/vedtak").status_code == 404  # no log entry was left


def test_rejecting_an_unknown_import_is_not_found(client):
    assert reject(client, "/importer/999").status_code == 404

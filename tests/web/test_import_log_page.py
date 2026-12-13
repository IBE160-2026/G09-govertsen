"""Story 4.4: the import log (FR-21, FR-16, AD-3)."""

import re
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pts.clock import Clock
from pts.services.jobs import register_new_revision
from pts.services.seed import DEMO_TODAY, reset_database
from pts.web.app import create_app

TESTDATA = Path(__file__).resolve().parents[2] / "testdata"
ORIGIN = "http://127.0.0.1"
EXAMPLES = [
    "valid.xlsx",
    "invalid-stopped.xlsx",
    "invalid-date.xlsx",
    "invalid-weight.xlsx",
    "invalid-comment.xlsx",
    "unknown-job.xlsx",
    "duplicate-job-id.xlsx",
    "revision-mismatch.xlsx",
    "locked-field-changed.xlsx",
    "delay.xlsx",
]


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


def upload(client, name) -> str:
    files = {"fil": (name, (TESTDATA / name).read_bytes())}
    response = client.post("/importer", files=files, follow_redirects=False)
    return response.headers["location"].split("?")[0]


def shown_parts(html: str) -> str:
    """The summary and the lists of a change view, without header and buttons."""
    start = html.index('id="summary"')
    end = min(i for i in (html.find(m) for m in ('id="revisions"', 'id="decision"')) if i > 0)
    end = html.rindex("<section", 0, end)
    return html[start:end].strip().replace("/importlogg/", "/importer/")


@pytest.mark.parametrize("name", EXAMPLES)
def test_ad3_the_entry_shows_what_the_pending_view_showed(client, name):
    url = upload(client, name)
    before = client.get(url).text
    assert client.post(f"{url}/avvis").status_code == 200
    entry = client.get(url.replace("/importer/", "/importlogg/")).text
    assert shown_parts(entry) == shown_parts(before)
    assert "<dialog" not in entry and "<form" not in entry  # nothing can be changed


def test_fr21_the_list_and_an_entry_that_stays_after_later_changes(client, app):
    assert "Ingen importer er avgjort ennå." in client.get("/importlogg").text
    url = upload(client, "valid.xlsx")
    seen = re.search(r'name="fingerprint" value="([0-9a-f]+)"', client.get(url).text).group(1)
    client.post(f"{url}/godkjenn", data={"fingerprint": seen})
    listed = client.get("/importlogg").text
    entry_url = url.replace("/importer/", "/importlogg/")
    for text in ("valid.xlsx", "Godkjent", "Leverandør Alfa", "EXP-", f'href="{entry_url}"'):
        assert text in listed
    entry = client.get(entry_url).text
    assert "Rapportert revisjon" in entry
    with app.state.sessions() as session:
        register_new_revision(session, "PTS-0001", "Q", "Test")
    assert client.get(entry_url).text == entry


def test_an_unknown_entry_is_not_found(client):
    assert client.get("/importlogg/999").status_code == 404
    assert client.get(f"/importlogg/{2**63}").status_code == 404


def test_fr21_newest_first_with_results_and_counts(client, app):
    first = upload(client, "invalid-weight.xlsx")
    client.post(f"{first}/avvis")
    app.state.clock = Clock(DEMO_TODAY, datetime(2027, 1, 2, 9, 0))
    second = upload(client, "delay.xlsx")
    seen = re.search(r'name="fingerprint" value="([0-9a-f]+)"', client.get(second).text).group(1)
    client.post(f"{second}/godkjenn", data={"fingerprint": seen})
    listed = client.get("/importlogg").text
    newer, older = (u.replace("/importer/", "/importlogg/") for u in (second, first))
    assert listed.index(f'href="{newer}"') < listed.index(f'href="{older}"')
    rows = [re.sub(r"\s+", "", row) for row in listed.split("<tr>")[2:]]
    assert "<td>Godkjent</td><td>1</td><td>0</td><td>1</td>" in rows[0]
    assert "<td>Avvist</td><td>0</td><td>3</td>" in rows[1]
    assert "Importen ble avvist." in client.get(older).text
    assert "Importen ble avvist." not in client.get(newer).text
    assert "decision.js" not in client.get(newer).text


def test_fr16_each_row_shows_what_the_file_reported(client):
    url = upload(client, "revision-mismatch.xlsx")
    client.post(f"{url}/avvis")
    html = client.get(url.replace("/importer/", "/importlogg/")).text
    assert '<th scope="row">PTS-0008</th><td>B</td><td>C</td>' in html

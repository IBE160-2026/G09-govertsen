"""Story 6.5: the overview (FR-33, SM-17)."""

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


def test_sm17_the_figures_equal_the_documented_values(client):
    html = client.get("/oversikt").text
    for label, percent, count in (
        ("Sveiset", 47, 8),
        ("Overflatebehandlet", 24, 4),
        ("Levert", 12, 2),
    ):
        assert re.search(rf"{label}: {percent} %</span>\s*<span>{count} av 17<", html)
    assert "12 av 17 · 71 %" in html  # Material
    for room, percent in (("0101", 17), ("0102", 44), ("0412", 50)):
        assert re.search(rf'aria-label="Rom {room}">{percent} %<', html)
    assert "style=" not in html  # the content security policy would drop it


def test_fr33_each_action_card_opens_its_filter(client):
    html = client.get("/oversikt").text
    cards = list(
        re.findall(
            r'href="([^"]+)"><span class="summary-label">[^<]+</span> '
            r'<span class="summary-number">(\d+)<',
            html,
        )
    )
    assert cards == [  # in the planner's morning order
        ("/jobber?flagg=ready", "3"),
        ("/jobber?flagg=stopped", "2"),
        ("/jobber?flagg=delayed", "1"),
        ("/jobber?flagg=revision", "2"),
        ("/importer", "0"),
    ]
    assert "4 av 24 datoer" in html
    data = (TESTDATA / "valid.xlsx").read_bytes()
    client.post("/importer", files={"fil": ("valid.xlsx", data)})
    assert re.search(
        r'href="/importer"><span[^<]+</span> <span class="summary-number">1<',
        client.get("/oversikt").text,
    )


def test_fr33_with_no_jobs_a_short_text_and_a_new_job_link(client, app):
    with app.state.sessions() as session, session.begin():
        for table in reversed(Job.metadata.sorted_tables):
            if table.name not in ("supplier", "sequence"):
                session.execute(table.delete())
    html = client.get("/oversikt").text
    assert "Ingen jobber ennå." in html and 'href="/jobber/ny"' in html and "<svg" not in html


def test_the_overview_is_the_start_page(client):
    assert client.get("/").url.path == "/oversikt"

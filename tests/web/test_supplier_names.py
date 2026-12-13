"""Story 9.2: create and rename suppliers (FR-4)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from pts.db.tables import Supplier
from pts.services.seed import reset_database
from pts.web.app import create_app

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


def names(app):
    with app.state.sessions() as session:
        return list(session.scalars(select(Supplier.name).order_by(Supplier.id)))


def test_fr4_create_and_rename(client, app):
    html = client.post("/leverandorer", data={"name": "  Leverandør Delta "}).text
    assert "Leverandøren er lagt til." in html and "Leverandør Delta" in html
    assert names(app)[-1] == "Leverandør Delta"
    html = client.post("/leverandorer/4/navn", data={"name": "Leverandør Epsilon"}).text
    assert "Navnet er endret." in html and "Leverandør Delta" not in html
    assert len(names(app)) == 4
    # The same supplier may change the case of its own name.
    client.post("/leverandorer/4/navn", data={"name": "leverandør epsilon"})
    assert names(app)[-1] == "leverandør epsilon"


@pytest.mark.parametrize("url", ["/leverandorer", "/leverandorer/2/navn"])
@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("", "Navn må fylles ut."),
        ("LEVERANDØR ALFA", "Det finnes allerede en leverandør"),
        ("x" * 101, "høyst 100 tegn"),
        ("Delta\nEpsilon", "tegn som ikke kan brukes"),
        ("Del\x00ta", "tegn som ikke kan brukes"),
    ],
)
def test_fr4_a_refused_name_stores_nothing(client, app, url, name, message):
    before = names(app)
    html = client.post(url, data={"name": name}).text
    assert message in html and "Leverandøren ble ikke lagret." in html
    assert names(app) == before


def test_fr4_there_is_no_delete_and_an_unknown_supplier_is_not_found(client):
    assert client.delete("/leverandorer/1").status_code in (404, 405)
    assert client.get("/leverandorer/99/navn").status_code == 404
    assert client.post("/leverandorer/99/navn", data={"name": "Ny"}).status_code == 404


def test_fr4_a_new_supplier_can_be_used_for_a_job_and_a_file(client):
    client.post("/leverandorer", data={"name": "=Leverandør Delta"})
    job = {"room": "1", "drawing_number": "DEMO-7", "revision": "A", "supplier": "4"}
    client.post("/jobber/ny", data=job | {"due_date": "18.12.2026"})
    page = client.post("/leverandorer/4/leverandorfil")
    assert page.status_code == 200 and "/eksporter/" in page.text

"""Story 7.1: record a manual update (FR-28, FR-30, AD-15)."""

import html as html_module
import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from pts.db.tables import HistoryEntry, Job
from pts.services.seed import reset_database
from pts.web.app import create_app

ORIGIN = "http://127.0.0.1"
URL = "/jobber/PTS-0001/oppdater"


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


def form(client, url=URL) -> dict[str, str]:
    """The update form as a browser would send it unchanged."""
    page = client.get(url).text
    sent = dict(re.findall(r'name="(\w+)" type="(?:text|hidden)" value="([^"]*)"', page))
    sent["seen"] = re.search(r'name="seen" value="(\d+)"', page)[1]
    for name, body in re.findall(r'<select id="[^"]+" name="(\w+)">(.*?)</select>', page, re.S):
        chosen = re.search(r'<option value="([^"]*)" selected>', body)
        first = re.search(r'<option value="([^"]*)"', body)
        sent[name] = (chosen or first)[1]
    for name, body in re.findall(
        r'<textarea id="[^"]+" name="(\w+)"[^>]*>\n(.*?)</textarea>', page, re.S
    ):
        sent[name] = html_module.unescape(body)
    return sent


def stored(app, job_id="PTS-0001"):
    with app.state.sessions() as session:
        job = session.get(Job, job_id)
        keys = ("kontrollert", "weight", "stopped", "stop_reason", "comment")
        values = {k: getattr(job, {"kontrollert": "inspected"}.get(k, k)) for k in keys}
        entries = session.scalars(
            select(HistoryEntry).where(HistoryEntry.job_id == job_id).order_by(HistoryEntry.seq)
        ).all()
        return values, [(e.source, e.field, e.old_value, e.new_value, e.user) for e in entries]


def test_fr28_saving_the_unchanged_form_changes_nothing(client, app):
    for job_id in ("PTS-0001", "PTS-0004", "PTS-0005", "PTS-0009"):
        url = f"/jobber/{job_id}/oppdater"
        before = stored(app, job_id)
        assert "Ingenting var endret." in client.post(url, data=form(client, url)).text
        assert stored(app, job_id) == before


def test_fr28_a_valid_change_has_history_with_old_and_new(client, app):
    sent = form(client) | {"inspected": "23.11.2026", "weight": "64,5", "comment": "Ringte i dag"}
    html = client.post(URL, data=sent).text
    assert "Jobben er oppdatert:" in html and "Manuell oppdatering" in html
    values, entries = stored(app)
    assert values["comment"] == "Ringte i dag" and str(values["weight"]) == "64.5"
    assert [(e[0], e[1], e[4]) for e in entries] == [
        ("manual_update", key, "Planlegger (demo)") for key in ("inspected", "weight", "comment")
    ]
    assert entries[1][2:4] == ("125.5", "64.5")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"stopped": "Kanskje"}, "R1:"),
        ({"stopped": "Ja"}, "R2: Stoppet er Ja, men årsak til stopp mangler."),
        ({"stopped": "Ja", "stop_reason": "other", "comment": ""}, "R2:"),
        ({"inspected": "neste uke"}, "R5:"),
        ({"inspected": "01.01.1999"}, "R5:"),
        ({"weight": "0"}, "R8:"),
        ({"weight": "tung"}, "R8:"),
        ({"weight": "1e999999"}, "R8:"),
        ({"comment": "x" * 1001}, "R9: Kommentaren har 1001 tegn."),
    ],
)
def test_fr28_a_rule_break_is_refused_with_rule_and_text(client, app, change, message):
    before = stored(app)
    html = client.post(URL, data=form(client) | change).text
    assert "Oppdateringen ble ikke lagret." in html and message in html
    assert stored(app) == before


def test_fr30_stoppet_nei_clears_the_reason_and_keeps_the_comment(client, app):
    client.post(
        URL, data=form(client) | {"stopped": "Ja", "stop_reason": "other", "comment": "Venter"}
    )
    client.post(URL, data=form(client) | {"stopped": "Nei"})
    values, entries = stored(app)
    assert (values["stopped"], values["stop_reason"], values["comment"]) == (False, None, "Venter")
    assert [e[1] for e in entries][-2:] == ["stopped", "stop_reason"]


def test_fr28_a_change_made_meanwhile_is_not_overwritten(client, app):
    old = form(client)
    client.post(URL, data=form(client) | {"comment": "Først"})
    html = client.post(URL, data=old | {"weight": "1"}).text
    assert "jobben er endret siden du åpnet skjemaet" in html and "Først" in html
    assert stored(app)[0]["comment"] == "Først" and len(stored(app)[1]) == 1
    assert "jobben er endret" in client.post(URL, data={}).text


def test_fr28_a_closed_or_unknown_job_cannot_be_updated(client, app):
    sent = form(client)
    client.post("/jobber/PTS-0001/lukk")
    assert "Jobben er lukket" in client.post(URL, data=sent | {"comment": "x"}).text
    assert stored(app)[0]["comment"] is None
    assert "Manuell oppdatering</a>" not in client.get("/jobber/PTS-0001").text
    assert client.post("/jobber/PTS-9999/oppdater", data=sent).status_code == 404

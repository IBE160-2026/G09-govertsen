"""Story 5.1: the job list (FR-23, AD-11)."""

import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from pts.db.tables import Job
from pts.domain.fields import CHOICE_LABELS
from pts.services.seed import DEMO_JOBS, reset_database
from pts.web.app import NO_AREA_VALUE, create_app
from pts.web.texts import ACTION_LABELS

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


def listed(html: str) -> list[str]:
    return re.findall(r'<th scope="row" class="nowrap"><a href="/jobber/(PTS-\d+)">', html)


def test_fr23_every_job_is_listed_with_its_fields(client):
    html = client.get("/jobber", params={"lukkede": "1"}).text
    assert sorted(listed(html)) == [demo.job_id for demo in DEMO_JOBS]
    assert "Område A · Rom 0101 (4 jobber)" in html
    assert html.index("Område A ·") < html.index("Område B ·") < html.index("Uten område ·")
    for column in ("Jobb-ID", "Leverandør", "Frist", "Vekt", "DEMO-1001", "125,5", "20.11.2026"):
        assert column in html
    assert html.count('aria-expanded="true"') == html.count('class="group-row"')


def test_fr23_filters_are_query_parameters(client):
    html = client.get("/jobber", params={"leverandor": "Leverandør Beta"}).text
    assert listed(html) and set(listed(html)) == {"PTS-0007", "PTS-0008", "PTS-0009"}
    assert '<option value="Leverandør Beta" selected>' in html and "Nullstill" in html
    html = client.get("/jobber", params={"omrade": NO_AREA_VALUE}).text
    assert set(listed(html)) == {"PTS-0006", "PTS-0011", "PTS-0015"}
    html = client.get("/jobber", params={"rom": "0101", "omrade": "Område A"}).text
    assert set(listed(html)) == {"PTS-0001", "PTS-0002", "PTS-0010", "PTS-0012"}


def test_a_filter_without_result_can_be_cleared(client):
    html = client.get("/jobber", params={"rom": "finnes-ikke"}).text
    assert "Ingen jobber passer filteret." in html and 'href="/jobber">Nullstill<' in html


def test_no_jobs_offers_a_new_job(client, app):
    with app.state.sessions() as session, session.begin():
        for table in reversed(Job.metadata.sorted_tables):
            if table.name not in ("supplier", "sequence"):
                session.execute(table.delete())
    html = client.get("/jobber").text
    assert "Ingen jobber ennå." in html and 'href="/jobber/ny">Ny jobb<' in html


def test_a_new_job_is_listed_at_once_with_stage_material(client):
    data = {
        "room": "0999",
        "area": "",
        "drawing_number": "DEMO-9999",
        "revision": "A",
        "supplier": "1",
        "due_date": "01.02.2027",
    }
    client.post("/jobber/ny", data=data)
    html = client.get("/jobber", params={"rom": "0999"}).text
    assert len(listed(html)) == 1 and "DEMO-9999" in html and "<td>Material</td>" in html


def test_fr23_each_value_stands_in_its_column(client):
    html = client.get("/jobber").text
    headers = re.findall(r'<th scope="col">([^<]*)</th>', html)
    row = re.search(r'<tr class="job-row" data-href="/jobber/PTS-0004">(.*?)</tr>', html, re.S)
    cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row.group(1), re.S)
    shown = dict(zip(headers, cells, strict=True))
    assert shown["Tegningsnummer"] == "DEMO-2001" and shown["Revisjon"] == "C"
    assert shown["Område"] == "Område B" and shown["Rom"] == "0205"
    assert "Flagg" in shown and "Material" not in shown["Flagg"]
    assert shown["Sveiset"] == "04.11.2026" and shown["Vekt (kg)"] == "310"
    assert shown["Sist sendt"] == "20.11.2026"  # the latest of its two exports
    assert "/static/jobs.js?v=" in html


def test_fr24_list_and_detail_show_the_same_flags(client):
    html = client.get("/jobber", params={"lukkede": "1"}).text
    seen = {}
    for demo in DEMO_JOBS:
        row = re.search(rf'data-href="/jobber/{demo.job_id}">(.*?)</tr>', html, re.S).group(1)
        listed_flags = re.findall(r'<span class="flag flag-[a-z-]+">([^<]+)</span>', row)
        detail = client.get(f"/jobber/{demo.job_id}").text
        assert re.findall(r'<li class="flag flag-[a-z-]+">([^<]+)</li>', detail) == listed_flags
        seen[demo.job_id] = listed_flags
    reason = CHOICE_LABELS["stop_reason"]["drawing_issue"]
    assert f"Stoppet: {reason}" in seen["PTS-0005"]
    assert "Ny revisjon – send oppdatert fil til leverandøren" in seen["PTS-0008"]


def test_fr25_each_action_filter_shows_the_counted_jobs(client):
    html = client.get("/jobber").text
    assert "PTS-0016" not in html  # closed jobs are hidden by default
    for key, label in ACTION_LABELS.items():
        count = int(re.search(rf'<option value="{key}">{label} \((\d+)\)</option>', html)[1])
        shown = client.get("/jobber", params={"flagg": key}).text
        assert len(listed(shown)) == count > 0
        assert f'<option value="{key}" selected>' in shown and "Nullstill" in shown


def test_when_every_job_is_closed_the_page_says_so(client, app):
    with app.state.sessions() as session, session.begin():
        for job in session.scalars(select(Job)):
            job.closed_by_hand = True
    html = client.get("/jobber").text
    assert "Ingen åpne jobber." in html and "Ingen jobber passer filteret." not in html


def test_fr34_search_is_a_query_parameter_beside_the_filters(client):
    html = client.get("/jobber", params={"sok": "demo-100", "leverandor": "Leverandør Beta"}).text
    assert listed(html) == ["PTS-0007"]
    assert 'value="demo-100"' in html and "Nullstill" in html
    by_comment = client.get("/jobber", params={"sok": "SVEISEMETODE"}).text
    assert listed(by_comment) == ["PTS-0009"]
    assert '<option value="stopped">Stoppet (1)</option>' in by_comment  # counts follow

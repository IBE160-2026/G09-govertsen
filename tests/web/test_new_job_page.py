"""FR-1 «Ny jobb», UX-DR3 form behaviour, the Norwegian 400 page and anti-framing headers."""

import re

import pytest
from fastapi.testclient import TestClient

from pts.web.app import create_app

BASE = "http://127.0.0.1:8000"
CREATED_1 = "/jobber/PTS-0001?opprettet=1"
ORIGIN = {"origin": BASE}
VALID = {
    "room": "Rom 101",
    "area": "",
    "drawing_number": "DEMO-1001",
    "revision": "A",
    "supplier": "1",
    "due_date": "27.11.2026",
}


@pytest.fixture
def client(settings):
    return TestClient(create_app(settings), base_url=BASE)


def post(client, data, **kwargs):
    return client.post("/jobber/ny", data=data, headers=ORIGIN, **kwargs)


def input_tag(html: str, key: str) -> str:
    match = re.search(rf'<(?:input|select) id="field-{key}"[^>]*>', html)
    assert match, f"no field {key}"
    return match.group(0)


def test_jobber_has_the_new_job_button(client):
    html = client.get("/jobber").text
    assert '<a class="button button-primary" href="/jobber/ny">Ny jobb</a>' in html
    assert 'role="status"' not in html


def test_fr1_form_has_labelled_fields_suppliers_and_date_hint(client):
    response = client.get("/jobber/ny")
    assert response.status_code == 200
    html = response.text
    for key, label in [
        ("room", "Rom"),
        ("area", "Område"),
        ("drawing_number", "Tegningsnummer"),
        ("revision", "Revisjon"),
        ("supplier", "Leverandør"),
        ("due_date", "Frist"),
    ]:
        assert f'<label for="field-{key}">{label}' in html
    assert "(valgfritt)" in html
    for name in ("Leverandør Alfa", "Leverandør Beta", "Leverandør Gamma"):
        assert name in html
    assert 'id="field-due_date-hint">dd.mm.åååå<' in html
    assert 'aria-describedby="field-due_date-hint"' in input_tag(html, "due_date")
    assert "autofocus" not in html
    assert 'href="/jobber" aria-current="true">Jobber<' in html


def test_fr1_create_redirects_to_the_new_job_with_a_status_message(client):
    response = post(client, VALID, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == CREATED_1
    html = client.get(response.headers["location"]).text
    assert (
        '<p class="status" role="status" tabindex="-1" autofocus>Jobb PTS-0001 er opprettet</p>'
        in html
    )
    assert "<h1>PTS-0001 · DEMO-1001 · Rev. A</h1>" in html


def test_fr1_second_job_with_the_same_drawing_gets_the_next_id(client):
    post(client, VALID)
    response = post(client, VALID, follow_redirects=False)
    assert response.headers["location"] == "/jobber/PTS-0002?opprettet=1"


def test_jobber_shows_no_creation_message_any_more(client):
    post(client, VALID)
    html = client.get("/jobber", params={"opprettet": "PTS-0001"}).text
    assert 'role="status"' not in html


def test_fr1_missing_fields_are_shown_at_each_field_and_input_is_kept(client):
    data = {**VALID, "room": "", "revision": "  ", "drawing_number": "DEMO-2002"}
    response = post(client, data)
    assert response.status_code == 200
    html = response.text
    assert 'role="alert"' in html
    assert 'id="field-room-error">Rom må fylles ut.<' in html
    assert 'id="field-revision-error">Revisjon må fylles ut.<' in html
    room = input_tag(html, "room")
    assert 'aria-invalid="true"' in room and 'aria-describedby="field-room-error"' in room
    assert "autofocus" in room
    assert "autofocus" not in input_tag(html, "revision")
    assert html.count("autofocus") == 1
    assert 'value="DEMO-2002"' in input_tag(html, "drawing_number")
    assert '<option value="1" selected>' in html
    assert 'value="27.11.2026"' in input_tag(html, "due_date")
    # Nothing was stored: the next valid job still gets the first Job ID.
    assert post(client, VALID, follow_redirects=False).headers["location"] == CREATED_1


def test_fr1_empty_form_focuses_the_first_field(client):
    html = post(client, {}).text
    assert "autofocus" in input_tag(html, "room")
    assert "autofocus" not in input_tag(html, "area")
    assert "Leverandør må fylles ut." in html
    assert "Frist må fylles ut." in html


@pytest.mark.parametrize("due_date", ["31.02.2026", "i morgen"])
def test_fr1_invalid_due_date_is_shown_at_the_field(client, due_date):
    response = post(client, {**VALID, "due_date": due_date})
    assert response.status_code == 200
    due = input_tag(response.text, "due_date")
    assert 'aria-describedby="field-due_date-hint field-due_date-error"' in due
    assert "autofocus" in due
    assert f'value="{due_date}"' in due
    assert "Frist må være en gyldig dato" in response.text
    assert post(client, VALID, follow_redirects=False).headers["location"] == CREATED_1


def test_fr1_iso_due_date_is_accepted(client):
    response = post(client, {**VALID, "due_date": "2026-11-27"}, follow_redirects=False)
    assert response.status_code == 303


def test_fr1_unknown_supplier_is_shown_at_the_field(client):
    response = post(client, {**VALID, "supplier": "99"})
    assert response.status_code == 200
    assert 'id="field-supplier-error">Velg en leverandør fra listen.<' in response.text
    assert "autofocus" in input_tag(response.text, "supplier")


def test_entered_text_is_escaped_when_shown_again(client):
    html = post(client, {**VALID, "room": '"><b>x', "due_date": ""}).text
    assert '"><b>x' not in html
    assert "&#34;&gt;&lt;b&gt;x" in html


def test_new_job_post_needs_own_origin(client):
    response = client.post("/jobber/ny", data=VALID)
    assert response.status_code == 403


def test_invalid_request_shows_the_norwegian_error_page(settings):
    app = create_app(settings)

    @app.get("/needs-number")
    def needs_number(n: int):
        return n

    response = TestClient(app, base_url=BASE).get("/needs-number", params={"n": "x"})
    assert response.status_code == 400
    assert response.headers["content-type"].startswith("text/html")
    assert "Forespørselen kunne ikke behandles" in response.text
    assert "Ingenting ble endret" in response.text
    assert "detail" not in response.text


@pytest.mark.parametrize(
    ("method", "path", "headers"),
    [
        ("GET", "/jobber", {}),
        ("GET", "/jobber/ny", {}),
        ("GET", "/static/pts.css", {}),
        ("GET", "/finnes-ikke", {}),
        ("GET", "/jobber", {"host": "example.com"}),
        ("POST", "/jobber/ny", {}),
    ],
)
def test_every_response_forbids_framing(client, method, path, headers):
    response = client.request(method, path, headers=headers)
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert response.headers["x-frame-options"] == "DENY"


@pytest.mark.parametrize(
    ("path", "params", "status"),
    [("/needs-number", {"n": "x"}, 400), ("/crash", {}, 500)],
)
def test_error_pages_forbid_framing(settings, path, params, status):
    app = create_app(settings)

    @app.get("/needs-number")
    def needs_number(n: int):
        return n

    @app.get("/crash")
    def crash():
        raise RuntimeError("boom")

    client = TestClient(app, base_url=BASE, raise_server_exceptions=False)
    response = client.get(path, params=params)
    assert response.status_code == status
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert response.headers["x-frame-options"] == "DENY"


@pytest.mark.parametrize("due_date", ["31.12.1999", "01.01.2100"])
def test_due_date_outside_the_range_is_shown_and_nothing_saved(client, settings, due_date):
    response = post(client, {**VALID, "due_date": due_date})
    assert response.status_code == 200
    assert (
        'id="field-due_date-error">Datoen må være mellom 01.01.2000 og 31.12.2099.<'
        in response.text
    )
    assert post(client, VALID, follow_redirects=False).headers["location"] == CREATED_1


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("room", "x" * 51, "Rom kan ha høyst 50 tegn."),
        ("area", "x" * 51, "Område kan ha høyst 50 tegn."),
        ("drawing_number", "x" * 51, "Tegningsnummer kan ha høyst 50 tegn."),
        ("revision", "x" * 11, "Revisjon kan ha høyst 10 tegn."),
        ("room", "01\x0b01", "Rom inneholder et tegn som ikke kan lagres"),
        ("revision", "B\u200b", "Revisjon inneholder et usynlig tegn."),
    ],
)
def test_text_limits_are_shown_at_the_field_and_nothing_saved(client, key, value, message):
    response = post(client, {**VALID, key: value})
    assert response.status_code == 200
    assert f'id="field-{key}-error">{message}' in response.text
    assert 'aria-invalid="true"' in input_tag(response.text, key)
    assert post(client, VALID, follow_redirects=False).headers["location"] == CREATED_1

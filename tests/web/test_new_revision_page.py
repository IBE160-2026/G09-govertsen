"""FR-3 «Ny revisjon»: the button, the form, the status messages and the 404 page."""

import re
from datetime import date

import pytest
from fastapi.testclient import TestClient

from pts.db.tables import HistoryEntry, Job
from pts.web.app import create_app

BASE = "http://127.0.0.1:8000"
ORIGIN = {"origin": BASE}
FORM = "/jobber/PTS-0001/ny-revisjon"
VALID = {
    "room": "Rom 101",
    "area": "",
    "drawing_number": "DEMO-1001",
    "revision": "B",
    "supplier": "1",
    "due_date": "09.12.2026",
}


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    client = TestClient(app, base_url=BASE)
    client.post("/jobber/ny", data=VALID, headers=ORIGIN)
    return client


def job(app) -> Job:
    with app.state.sessions() as session:
        found = session.get(Job, "PTS-0001")
        session.expunge(found)
        return found


def change_job(app, **values):
    with app.state.sessions.begin() as session:
        found = session.get(Job, "PTS-0001")
        for key, value in values.items():
            setattr(found, key, value)


def save(client, revision, path=FORM, **kwargs):
    return client.post(path, data={"revision": revision}, headers=ORIGIN, **kwargs)


def revision_input(html: str) -> str:
    match = re.search(r'<input id="field-revision"[^>]*>', html)
    assert match, "no revision field"
    return match.group(0)


def test_fr3_job_detail_has_the_new_revision_button(client):
    html = client.get("/jobber/PTS-0001").text
    assert '<p class="actions"><a class="button" href="/jobber/PTS-0001/ny-revisjon">' in html
    assert ">Ny revisjon</a>" in html


def test_fr3_form_names_the_job_and_shows_the_current_revision(client):
    response = client.get(FORM)
    assert response.status_code == 200
    html = response.text
    assert html.count("<h1>") == 1
    assert "<h1>Ny revisjon · PTS-0001 · DEMO-1001</h1>" in html
    assert "<p>Nåværende revisjon: <strong>B</strong></p>" in html
    assert '<label for="field-revision">Ny revisjon</label>' in html
    field = revision_input(html)
    assert 'value=""' in field
    assert 'aria-required="true"' in field
    assert "autofocus" not in html
    assert 'action="/jobber/PTS-0001/ny-revisjon"' in html
    assert '<button class="button button-primary" type="submit">Lagre revisjon</button>' in html
    assert '<a class="button" href="/jobber/PTS-0001">Avbryt</a>' in html
    assert html.count("button-primary") == 1
    assert 'role="alert"' not in html
    assert 'href="/jobber" aria-current="true">Jobber<' in html


def test_ad2_showing_the_form_writes_nothing(client, settings):
    before = settings.database_path.read_bytes()
    client.get(FORM)
    assert settings.database_path.read_bytes() == before


def test_fr3_new_revision_redirects_with_the_registered_message(app, client):
    change_job(app, revision_mismatch_flag=True)
    response = save(client, "C", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/jobber/PTS-0001?revisjon=ny&rev=C"
    html = client.get(response.headers["location"]).text
    assert "<h1>PTS-0001 · DEMO-1001 · Rev. C</h1>" in html
    assert (
        '<p class="status" role="status" tabindex="-1" autofocus>'
        "Revisjon C er registrert. Jobben merkes for ny leverandørfil.</p>"
    ) in html
    saved = job(app)
    assert (saved.revision, saved.new_revision_mark, saved.revision_mismatch_flag) == (
        "C",
        True,
        False,
    )


def test_fr3_new_revision_leaves_stage_dates_and_writes_no_history(app, client):
    day = date(2026, 11, 20)
    change_job(app, material=day, welded=day)
    save(client, "C")
    saved = job(app)
    assert (saved.material, saved.welded, saved.inspected) == (day, day, None)
    with app.state.sessions() as session:
        assert session.query(HistoryEntry).count() == 0
    assert "Ingen historikk ennå." in client.get("/jobber/PTS-0001").text


@pytest.mark.parametrize("raw", ["B", " B "])
def test_fr3_same_revision_redirects_with_the_unchanged_message(app, client, raw):
    response = save(client, raw, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/jobber/PTS-0001?revisjon=uendret&rev=B"
    html = client.get(response.headers["location"]).text
    assert (
        '<p class="status" role="status" tabindex="-1" autofocus>Revisjonen er uendret (B).</p>'
        in html
    )
    saved = job(app)
    assert (saved.revision, saved.new_revision_mark) == ("B", False)


def test_fr3_same_revision_keeps_the_mark(app, client):
    save(client, "C")
    response = save(client, "C", follow_redirects=False)
    assert response.headers["location"] == "/jobber/PTS-0001?revisjon=uendret&rev=C"
    saved = job(app)
    assert (saved.revision, saved.new_revision_mark) == ("C", True)


@pytest.mark.parametrize("raw", ["", "   "])
def test_fr3_empty_revision_shows_the_form_again_with_the_error(app, client, raw, settings):
    before = settings.database_path.read_bytes()
    response = save(client, raw)
    assert response.status_code == 200  # re-render, as «Ny jobb»
    html = response.text
    assert '<p class="alert" role="alert">' in html
    assert (
        '<span class="field-error" id="field-revision-error">Revisjon må fylles ut.</span>' in html
    )
    field = revision_input(html)
    assert 'aria-invalid="true"' in field
    assert 'aria-describedby="field-revision-error"' in field
    assert "autofocus" in field
    assert f'value="{raw}"' in field
    assert html.count("autofocus") == 1
    assert "<h1>Ny revisjon · PTS-0001 · DEMO-1001</h1>" in html
    assert settings.database_path.read_bytes() == before


def test_fr3_revision_text_is_escaped_in_form_and_message(app, client):
    change_job(app, revision="<b>")
    assert "<strong>&lt;b&gt;</strong>" in client.get(FORM).text
    html = save(client, "<i>").text
    assert "Revisjon &lt;i&gt; er registrert." in html
    assert "<i>" not in html


@pytest.mark.parametrize("path", ["/jobber/PTS-9999/ny-revisjon", "/jobber/xyz/ny-revisjon"])
def test_fr3_unknown_job_shows_the_404_page(client, path):
    response = client.get(path)
    assert response.status_code == 404
    assert "Siden finnes ikke" in response.text
    response = save(client, "C", path=path)
    assert response.status_code == 404
    assert "Siden finnes ikke" in response.text


def test_fr3_unknown_job_with_empty_revision_is_404(client):
    response = save(client, "", path="/jobber/PTS-9999/ny-revisjon")
    assert response.status_code == 404


def test_fr3_status_messages_need_the_exact_flag(client):
    assert 'role="status"' not in client.get("/jobber/PTS-0001?revisjon=ja&rev=B").text
    assert 'role="status"' not in client.get("/jobber/PTS-0001?revisjon=ny").text


def test_fr3_status_shows_when_rev_matches_the_current_revision(client):
    html = client.get("/jobber/PTS-0001?revisjon=ny&rev=B").text
    assert "Revisjon B er registrert." in html
    html = client.get("/jobber/PTS-0001?revisjon=uendret&rev=B").text
    assert "Revisjonen er uendret (B)." in html


@pytest.mark.parametrize("flag", ["ny", "uendret"])
def test_fr3_stale_status_link_shows_no_message(client, flag):
    # A reload or bookmark after the revision changed again claims nothing.
    save(client, "C")
    assert 'role="status"' not in client.get(f"/jobber/PTS-0001?revisjon={flag}&rev=B").text


def test_fr3_saved_revision_is_url_encoded_in_the_redirect(client):
    response = save(client, " C&D ", follow_redirects=False)
    assert response.headers["location"] == "/jobber/PTS-0001?revisjon=ny&rev=C%26D"
    assert "Revisjon C&amp;D er registrert." in client.get(response.headers["location"]).text


def test_fr3_status_message_comes_before_the_actions(client):
    html = save(client, "C").text
    assert html.index('role="status"') < html.index('class="actions"')
    assert 'role="status"' not in client.get("/jobber/PTS-0001").text


def test_ad12_save_without_origin_is_refused(app, client):
    response = client.post(FORM, data={"revision": "C"})
    assert response.status_code == 403
    assert job(app).revision == "B"


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        ("C\u200b", "Revisjon inneholder et usynlig tegn."),
        ("X" * 11, "Revisjon kan ha høyst 10 tegn."),
        ("C\x0bD", "Revisjon inneholder et tegn som ikke kan lagres"),
    ],
)
def test_revision_input_rules_show_the_form_again_and_save_nothing(
    app, client, settings, raw, message
):
    before = settings.database_path.read_bytes()
    response = save(client, raw)
    assert response.status_code == 200
    assert f'<span class="field-error" id="field-revision-error">{message}' in response.text
    assert 'aria-invalid="true"' in revision_input(response.text)
    assert settings.database_path.read_bytes() == before
    assert (job(app).revision, job(app).new_revision_mark) == ("B", False)

"""FR-6, AD-2, AD-5, AD-11: Leverandører, generating, confirmation and download."""

import logging
import re
from datetime import date
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy import func, select

import pts.services.exports as exports_module
import pts.web.app as app_module
from pts.db.tables import Export, Job
from pts.services.errors import AppError
from pts.services.exports import EXPORT_FAILED
from pts.settings import Settings
from pts.web.app import create_app

BASE = "http://127.0.0.1:8000"
ORIGIN = {"origin": BASE}
EXPORT_DAY = date(2026, 12, 13)
EXPORT_ID = "EXP-20261213-0001"


def job_data(supplier="1", room="0101"):
    return {
        "room": room,
        "area": "",
        "drawing_number": "DEMO-1001",
        "revision": "A",
        "supplier": supplier,
        "due_date": "09.12.2026",
    }


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(data_dir=tmp_path / "data", demo_today=EXPORT_DAY)


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    client = TestClient(app, base_url=BASE)
    for data in (job_data(), job_data(room="0102"), job_data(supplier="2")):
        assert client.post("/jobber/ny", data=data, headers=ORIGIN).status_code == 200
    return client


def generate(client, supplier_id=1):
    return client.post(
        f"/leverandorer/{supplier_id}/leverandorfil", headers=ORIGIN, follow_redirects=False
    )


def export_count(app) -> int:
    with app.state.sessions() as session:
        return session.scalar(select(func.count()).select_from(Export))


def supplier_rows(html: str) -> dict[str, str]:
    """Supplier name -> «Sist sendt» cell."""
    rows = re.findall(r'<th scope="row">([^<]*)</th>\s*<td class="nowrap">([^<]*)</td>', html)
    return dict(rows)


def test_fr6_supplier_list_with_one_named_button_each(client):
    response = client.get("/leverandorer")
    assert response.status_code == 200
    html = response.text
    assert "<h1>Leverandører</h1>" in html
    assert supplier_rows(html) == {
        "Leverandør Alfa": "–",
        "Leverandør Beta": "–",
        "Leverandør Gamma": "–",
    }
    assert '<th scope="col">Sist sendt</th>' in html
    for supplier_id, name in ((1, "Alfa"), (2, "Beta"), (3, "Gamma")):
        assert f'action="/leverandorer/{supplier_id}/leverandorfil"' in html
        assert (
            f'aria-label="Lag leverandørfil for Leverandør {name}">Lag leverandørfil</button>'
            in (html)
        )
    assert len(re.findall(r'aria-label="Lag leverandørfil for', html)) == 3
    assert "button-primary" not in html
    assert 'role="alert"' not in html


def test_confirm_redirects_to_a_page_that_starts_the_download(app, client):
    response = generate(client)
    assert response.status_code == 303
    assert response.headers["location"] == f"/eksporter/{EXPORT_ID}"
    page = client.get(response.headers["location"])
    assert page.status_code == 200
    html = page.text
    assert "<h1>Leverandørfil laget</h1>" in html
    assert (
        f'<p class="status" role="status">Leverandørfil {EXPORT_ID} for Leverandør Alfa er laget '
        "med 2 jobber. Nedlastingen starter.</p>"
    ) in html
    assert 'role="alert"' not in html
    assert f'<meta http-equiv="refresh" content="0; url=/eksporter/{EXPORT_ID}/fil">' in html
    assert f'href="/eksporter/{EXPORT_ID}/fil" download>Last ned {EXPORT_ID}.xlsx</a>' in html
    assert "<dt>Antall jobber</dt><dd>2</dd>" in html
    assert "<dt>Eksportdato</dt><dd>13.12.2026</dd>" in html
    assert 'href="/leverandorer" aria-current="true">Leverandører<' in html
    assert "<script" not in html


def test_confirmation_counts_one_job_in_the_singular(client):
    generate(client, 2)
    html = client.get("/eksporter/EXP-20261213-0001").text
    assert "for Leverandør Beta er laget med 1 jobb." in html


def test_download_is_the_saved_file_as_an_attachment_and_writes_nothing(client, settings):
    generate(client)
    before = settings.database_path.read_bytes()
    response = client.get(f"/eksporter/{EXPORT_ID}/fil")
    assert response.status_code == 200
    assert response.headers["content-disposition"] == f'attachment; filename="{EXPORT_ID}.xlsx"'
    assert response.headers["content-type"] == (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert response.content == (settings.export_dir / f"{EXPORT_ID}.xlsx").read_bytes()
    sheet = load_workbook(BytesIO(response.content))["Jobber"]
    assert [row[0] for row in sheet.iter_rows(min_row=2, values_only=True)] == [EXPORT_ID] * 2
    client.get(f"/eksporter/{EXPORT_ID}")
    assert settings.database_path.read_bytes() == before


@pytest.mark.parametrize(
    "path", ["/eksporter/EXP-20261213-9999", "/eksporter/EXP-20261213-9999/fil", "/eksporter/x/fil"]
)
def test_unknown_export_is_404(client, path):
    response = client.get(path)
    assert response.status_code == 404
    assert "Siden finnes ikke" in response.text


def test_last_sent_on_suppliers_and_job_pages(client):
    generate(client)
    assert supplier_rows(client.get("/leverandorer").text) == {
        "Leverandør Alfa": "13.12.2026",
        "Leverandør Beta": "–",
        "Leverandør Gamma": "–",
    }
    for job_id, shown in (
        ("PTS-0001", "13.12.2026"),
        ("PTS-0002", "13.12.2026"),
        ("PTS-0003", "–"),
    ):
        html = client.get(f"/jobber/{job_id}").text
        assert f"<dt>Sist sendt</dt><dd>{shown}</dd>" in html


def test_fr6_no_open_jobs_shows_a_message_and_stores_nothing(app, client, settings):
    response = generate(client, 3)
    assert response.status_code == 200
    assert (
        '<p class="alert" role="alert" tabindex="-1" autofocus>'
        "Leverandør Gamma har ingen åpne jobber. "
        "Ingen leverandørfil ble laget.</p>"
    ) in response.text
    assert "<h1>Leverandører</h1>" in response.text
    assert export_count(app) == 0
    assert not settings.export_dir.exists()


def test_closed_jobs_count_as_no_open_jobs(app, client):
    with app.state.sessions.begin() as session:
        session.get(Job, "PTS-0003").closed_by_hand = True
    assert "har ingen åpne jobber" in generate(client, 2).text
    assert export_count(app) == 0


def test_fail_shows_a_norwegian_message_and_leaves_nothing(
    app, client, settings, monkeypatch, caplog
):
    def failing_replace(source, target):
        raise OSError("disk full")

    monkeypatch.setattr(exports_module.os, "replace", failing_replace)
    response = generate(client)
    assert response.status_code == 500
    assert (
        '<p class="alert" role="alert" tabindex="-1" autofocus>'
        "Leverandørfilen for Leverandør Alfa ble ikke laget. "
        "Ingenting ble lagret. Prøv igjen.</p>"
    ) in response.text
    assert "disk full" not in response.text
    assert export_count(app) == 0
    assert list(settings.export_dir.iterdir()) == []
    errors = [r for r in caplog.records if r.name == "pts" and r.levelno == logging.ERROR]
    assert len(errors) == 1 and isinstance(errors[0].exc_info[1], OSError)


@pytest.mark.parametrize(("supplier_id", "status"), [("99", 404), ("abc", 400)])
def test_unknown_supplier_is_refused(app, client, supplier_id, status):
    response = client.post(f"/leverandorer/{supplier_id}/leverandorfil", headers=ORIGIN)
    assert response.status_code == status
    assert export_count(app) == 0


def test_generate_without_origin_is_refused(app, client):
    assert client.post("/leverandorer/1/leverandorfil").status_code == 403
    assert export_count(app) == 0


def test_confirmation_without_the_saved_file_does_not_start_a_download(client, settings):
    generate(client)
    (settings.export_dir / f"{EXPORT_ID}.xlsx").unlink()
    response = client.get(f"/eksporter/{EXPORT_ID}")
    assert response.status_code == 200
    html = response.text
    assert "<h1>Leverandørfil laget</h1>" in html
    assert "http-equiv" not in html
    assert f'href="/eksporter/{EXPORT_ID}/fil"' not in html
    assert "Nedlastingen starter" not in html
    assert (
        f'<p class="alert" role="alert">Filen {EXPORT_ID}.xlsx finnes ikke lenger i datamappen, '
        "så den kan ikke lastes ned. Eksporten er lagret.</p>"
    ) in html


def test_fail_when_the_database_is_also_unreadable_shows_nothing_was_created(
    app, client, monkeypatch
):
    def failing_generate(*args):
        raise AppError(EXPORT_FAILED) from RuntimeError("database is locked")

    def failing_list(session):
        raise RuntimeError("database is locked")

    monkeypatch.setattr(app_module, "generate_supplier_file", failing_generate)
    monkeypatch.setattr(app_module, "list_suppliers_with_last_export", failing_list)
    response = generate(client)
    assert response.status_code == 500
    assert "<h1>Noe gikk galt</h1>" in response.text
    assert (
        '<div class="card" role="alert"><p>Leverandørfilen ble ikke laget. Ingenting ble lagret. '
        "Prøv igjen.</p></div>"
    ) in response.text
    assert "database is locked" not in response.text
    assert response.headers["x-frame-options"] == "DENY"

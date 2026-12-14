"""Story 7.2: W12 to W15 on screen, and no approval with a conflict field (FR-14b)."""

import io
import re
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from pts.db.tables import Job
from pts.domain.comparison import Write
from pts.domain.history import IMPORT, MANUAL_UPDATE
from pts.services.errors import AppError
from pts.services.exports import generate_supplier_file
from pts.services.imports import IMPORT_HAS_CONFLICTS, approve_import, get_change_view
from pts.services.jobs import change_job
from pts.services.seed import ALFA, reset_database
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


def upload(client, name: str) -> str:
    files = {"fil": (name, (TESTDATA / name).read_bytes())}
    return client.post("/importer", files=files).text


def by_hand(client, job_id: str, **change) -> str:
    url = f"/jobber/{job_id}/oppdater"
    seen = re.search(r'name="seen" value="(\d+)"', client.get(url).text)[1]
    return client.post(url, data={"seen": seen, **change}).text


def approve(client, html: str) -> str:
    seen = re.search(r'name="fingerprint" value="([0-9a-f]+)"', html)
    sent = {"fingerprint": seen[1] if seen else "0"}
    return client.post("/importer/1/godkjenn", data=sent).text


def test_w12_shows_for_all_four_cases_and_the_log_keeps_them(client):
    html = upload(client, "stage-out-of-order.xlsx")
    for message in (
        "Sandblåst har dato, men Kontrollert mangler.",
        "Sveiset 01.12.2026 er fram i tid.",
        "Sandblåst 12.11.2026 blir fjernet av fila.",
        "Sveiset 02.11.2026 er før Material 04.11.2026.",
    ):
        assert message in html
    approve(client, html)
    assert "blir fjernet av fila" in client.get("/importlogg/1").text


def test_w13_names_the_missing_job_and_leaves_it_unchanged(client, app):
    html = upload(client, "missing-job.xlsx")
    assert "W13" in html and "Jobben mangler i fila." in html
    approve(client, html)
    assert "Jobben mangler i fila." in client.get("/importlogg/1").text
    with app.state.sessions() as session:
        assert session.get(Job, "PTS-0005").welded is None


def test_w13_is_not_given_for_a_closed_job(client):
    client.post("/jobber/PTS-0005/lukk")
    assert "Jobben mangler i fila." not in upload(client, "missing-job.xlsx")


def test_w15_on_a_conflict_field_stops_approval(client, app):
    # valid.xlsx sets Kontrollert 23.11 on PTS-0001; by hand it is 20.11 after the export.
    by_hand(client, "PTS-0001", inspected="20.11.2026")
    html = upload(client, "valid.xlsx")
    assert "W15" in html and "Kontrollert: PTS har «20.11.2026» (manuell oppdatering " in html
    assert "fila har «23.11.2026»" in html
    assert "Den kan ikke godkjennes før" in html and "/importer/1/godkjenn" not in html
    assert "kan ikke godkjennes" in approve(client, html)
    with app.state.sessions() as session:
        assert str(session.get(Job, "PTS-0001").inspected) == "2026-11-20"


def test_w15_on_a_kept_value_is_information_only(client, app):
    by_hand(client, "PTS-0005", inspected="20.11.2026")
    html = upload(client, "valid.xlsx")
    assert "Kontrollert: PTS-verdien «20.11.2026» beholdes" in html
    assert "/importer/1/godkjenn" in html
    approve(client, html)
    with app.state.sessions() as session:
        assert str(session.get(Job, "PTS-0005").inspected) == "2026-11-20"


def test_w12_after_a_manual_update_that_breaks_the_order(client, app):
    html = by_hand(client, "PTS-0006", welded="20.11.2026")
    assert "Jobben er oppdatert" in html
    assert "W12: Sveiset har dato, men Material mangler." in html
    with app.state.sessions() as session:
        assert str(session.get(Job, "PTS-0006").welded) == "2026-11-20"


def test_fr15b_approval_with_the_current_view_is_refused_for_a_conflict(client, app):
    by_hand(client, "PTS-0001", inspected="20.11.2026")
    upload(client, "valid.xlsx")
    with app.state.sessions() as session:
        current = get_change_view(session, 1, app.state.clock.today()).fingerprint
    with app.state.sessions() as session, pytest.raises(AppError, match=IMPORT_HAS_CONFLICTS):
        approve_import(session, 1, current, app.state.clock, "T")
    html = client.post("/importer/1/godkjenn", data={"fingerprint": current})
    assert html.status_code == 200 and "kan ikke godkjennes" in html.text
    with app.state.sessions() as session:
        assert session.get(Job, "PTS-0002").welded is None


@pytest.mark.parametrize(
    ("first", "second", "rule"),
    [(MANUAL_UPDATE, IMPORT, "W14"), (IMPORT, MANUAL_UPDATE, "W15")],
    ids=["import last", "hand last"],
)
def test_fr27b_the_latest_history_entry_decides_the_cause(client, app, first, second, rule):
    upload(client, "valid.xlsx")
    for source, new, who in ((first, date(2026, 11, 19), "A"), (second, date(2026, 11, 20), "B")):
        with app.state.sessions() as session, session.begin():
            old = session.get(Job, "PTS-0001").inspected
            write = [Write("inspected", old, new)]
            change_job(session, "PTS-0001", write, source, None, who, app.state.clock.now())
    with app.state.sessions() as session:
        warned = get_change_view(session, 1, app.state.clock.today()).view.warnings
    found = [(w.result.rule, w.result.values["user"]) for w in warned]
    assert found == [(rule, "B")]


def test_w15_a_conflict_in_the_stop_group_is_not_hidden_by_r2(client, app):
    with app.state.sessions() as session, session.begin():
        session.get(Job, "PTS-0001").comment = "old"
    with app.state.sessions() as session:
        export = generate_supplier_file(session, ALFA, app.state.settings, app.state.clock, "T")
    workbook = load_workbook(app.state.settings.export_dir / f"{export.export_id}.xlsx")
    sheet = workbook["Jobber"]
    column = {cell.value: cell.column for cell in sheet[1]}
    row = next(n for n in range(2, 9) if sheet.cell(n, column["Jobb-ID"]).value == "PTS-0001")
    sheet.cell(row, column["Stoppet"], "Ja")
    sheet.cell(row, column["Årsak til stopp"], "Annet")
    sheet.cell(row, column["Kommentar / avviksbeskrivelse"], "new")
    saved = io.BytesIO()
    workbook.save(saved)
    by_hand(client, "PTS-0001", comment="")
    html = client.post("/importer", files={"fil": ("f.xlsx", saved.getvalue())}).text
    assert "W15" in html and "Den kan ikke godkjennes før" in html and ">R2</span>" not in html

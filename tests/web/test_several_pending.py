"""Story 7.4: several pending imports (FR-19, FR-20, FR-14b)."""

import html as html_module
import io
import re
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy import create_engine, text

from pts.db.tables import Job
from pts.services.exports import generate_supplier_file
from pts.services.seed import ALFA, init_database, reset_database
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


def upload(client, name: str, data: bytes | None = None) -> str:
    data = data or (TESTDATA / name).read_bytes()
    return client.post("/importer", files={"fil": (name, data)}).text


def approve(client, import_id: int) -> str:
    page = client.get(f"/importer/{import_id}").text
    seen = re.search(r'name="fingerprint" value="([0-9a-f]+)"', page)[1]
    return client.post(f"/importer/{import_id}/godkjenn", data={"fingerprint": seen}).text


def newer_file(app, inspected: date) -> bytes:
    """A file from a new export of Alfa, with PTS-0001 inspected on `inspected`."""
    with app.state.sessions() as session:
        export = generate_supplier_file(session, ALFA, app.state.settings, app.state.clock, "T")
    workbook = load_workbook(app.state.settings.export_dir / f"{export.export_id}.xlsx")
    sheet = workbook["Jobber"]
    column = {cell.value: cell.column for cell in sheet[1]}
    row = next(n for n in range(2, 9) if sheet.cell(n, column["Jobb-ID"]).value == "PTS-0001")
    sheet.cell(row, column["Kontrollert"], inspected)
    saved = io.BytesIO()
    workbook.save(saved)
    return saved.getvalue()


def test_fr20_after_an_approval_the_other_import_shows_the_current_value_and_w14(client, app):
    upload(client, "valid.xlsx")
    upload(client, "newer.xlsx", newer_file(app, date(2026, 11, 22)))
    assert "uavklart" not in client.get("/importer/2").text
    approve(client, 1)
    page = client.get("/importer/2").text
    assert "W14" in page and "i PTS «23.11.2026», i fila «22.11.2026»" in page
    listed = client.get("/importer").text
    assert re.search(r'<tr id="import-2">.*?<td>1</td>\s*</tr>', listed, re.S)


def test_fr19_an_older_and_a_newer_file_can_both_be_approved(client, app):
    upload(client, "valid.xlsx")
    upload(client, "newer.xlsx", newer_file(app, date(2026, 11, 22)))
    assert "Hele fila" in client.get("/importer/1").text  # W9 since the new export
    assert "Hele fila" not in client.get("/importer/2").text
    assert "Importen er godkjent" in approve(client, 2)
    page = client.get("/importer/1").text
    assert 'href="/jobber/Hele' not in page and "Hele fila" in page
    # The older file now meets the newer approval: PTS has 22.11, the file 23.11.
    sent = {}
    for name, seen in re.findall(r'name="sett-([^"]+)" value="([^"]*)"', page):
        sent |= {f"sett-{name}": html_module.unescape(seen), f"valg-{name}": "pts"}
    assert sent
    client.post("/importer/1/valg", data=sent)
    assert "Importen er godkjent" in approve(client, 1)
    with app.state.sessions() as session:
        assert session.get(Job, "PTS-0001").inspected == date(2026, 11, 22)  # kept
        assert session.get(Job, "PTS-0002").welded == date(2026, 11, 24)  # from the file
    log = client.get("/importlogg/1").text
    assert "Fila er fra eksport" in log and 'href="/jobber/Hele' not in log


def test_fr19_a_second_file_of_an_approved_export_can_only_be_rejected(client, app):
    upload(client, "valid.xlsx")
    upload(client, "newer.xlsx", newer_file(app, date(2026, 11, 22)))
    upload(client, "valid.xlsx")
    approve(client, 1)
    listed = client.get("/importer").text
    assert re.search(r'id="import-3">.*?Kan bare avvises', listed, re.S)
    page = client.get("/importer/3").text
    assert "F5: " in page and "Lagre valgene" not in page
    assert re.search(r"Importer som venter.{0,200}>2<", client.get("/oversikt").text, re.S)


def test_fr19_an_old_database_with_the_one_pending_index_accepts_two(settings):
    reset_database(settings)
    engine = create_engine(f"sqlite:///{settings.database_path}")
    index = "CREATE UNIQUE INDEX one_pending_import_per_supplier ON pending_import (supplier_id)"
    with engine.begin() as connection:
        connection.execute(text(index))
    init_database(settings).kw["bind"].dispose()
    with engine.connect() as connection:
        names = connection.execute(text("SELECT name FROM sqlite_master WHERE type='index'"))
        assert "one_pending_import_per_supplier" not in {row[0] for row in names}
    engine.dispose()

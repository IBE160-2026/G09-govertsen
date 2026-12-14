"""Story 8.1: preview a job package (FR-31)."""

import io
import re
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

from pts.services.seed import reset_database
from pts.web.app import create_app

ORIGIN = "http://127.0.0.1"
TESTDATA = Path(__file__).resolve().parents[2] / "testdata"
HEADERS = ["Rom", "Område", "Tegningsnummer", "Revisjon", "Frist"]


@pytest.fixture
def client(settings):
    reset_database(settings)
    app = create_app(settings)
    with TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN}) as client:
        yield client
    app.state.sessions.kw["bind"].dispose()


def package(rows, sheet="Jobbpakke", headers=HEADERS) -> bytes:
    workbook = Workbook()
    workbook.active.title = sheet
    workbook.active.append(headers)
    for row in rows:
        workbook.active.append(row)
    saved = io.BytesIO()
    workbook.save(saved)
    return saved.getvalue()


def preview(client, data, supplier="1", name="pakke.xlsx"):
    return client.post(
        "/jobbpakke", data={"leverandor": supplier}, files={"fil": (name, data)}
    ).text


def rows_of(html: str) -> list[str]:
    return re.findall(r'<tr><th scope="row">(\d+)</th>', html)


def test_fr31_the_example_shows_creations_a_skipped_row_and_a_duplicate(client, settings):
    before = settings.database_path.read_bytes()
    html = preview(client, (TESTDATA / "job-package.xlsx").read_bytes())
    assert rows_of(html) == ["2", "3", "5"]
    assert "3 jobber kan opprettes, 1 rad hoppes over." in html
    assert "Rad 4</strong>: Tegningsnummer" in html
    assert html.count("Tegningsnummeret finnes fra før i PTS.") == 1
    assert "PTS." in html.split('<th scope="row">5</th>')[1].split("</tr>")[0]
    assert "Ingenting er opprettet ennå." in html
    assert settings.database_path.read_bytes() == before


def test_fr31_bad_date_formula_and_repeats(client):
    day = datetime(2026, 12, 18)
    data = package(
        [
            ["0101", "A", "DEMO-7", "A", day],
            ["0101", "A", "demo-7", "A", "18.12.2026"],
            ["0101", "A", "DEMO-8", "A", "snart"],
            ["=1+1", "A", "DEMO-9", "A", day],
            ["0101", "A", "DEMO-10", None, day],
            [101, None, "DEMO-11", "A", day],
        ]
    )
    html = preview(client, data)
    assert rows_of(html) == ["2", "3", "7"]
    assert "Samme tegningsnummer står også på rad 2." in html
    assert html.count("<strong>Rad ") == 3
    assert "Fila har «snart»." in html and "Rom inneholder en formel." in html
    assert (
        client.post(
            "/jobbpakke", data={"leverandor": "9" * 5000}, files={"fil": ("p.xlsx", data)}
        ).status_code
        == 200
    )


@pytest.mark.parametrize(
    ("data", "name", "message"),
    [
        (b"not a workbook", "pakke.xlsx", "F1:"),
        (package([["1", "", "D", "A", "18.12.2026"]]), "pakke.csv", "F1:"),
        (package([["1", "", "D", "A", "x"]], sheet="Ark"), "pakke.xlsx", "F2:"),
        (package([], headers=HEADERS[:4]), "pakke.xlsx", "F2: Kolonnen «Frist» mangler."),
        (package([]), "pakke.xlsx", "F4:"),
        (package([["1", "", "D", "A", "x"]] * 501), "pakke.xlsx", "F1:"),
    ],
    ids=["not-zip", "wrong-name", "no-sheet", "no-column", "no-rows", "too-many"],
)
def test_fr31_a_bad_file_is_rejected_whole(client, data, name, message):
    html = preview(client, data, name=name)
    assert message in html and "Ingenting er lagret." in html and not rows_of(html)


def test_fr31_supplier_and_file_are_required(client):
    data = package([["1", "", "D", "A", "18.12.2026"]])
    assert "Velg en leverandør." in preview(client, data, supplier="")
    assert "Velg en leverandør." in preview(client, data, supplier="99")
    assert client.post("/jobbpakke", data={"leverandor": "1"}).status_code == 200
    assert 'href="/jobbpakke"' in client.get("/jobber").text

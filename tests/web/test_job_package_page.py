"""Story 8.1: preview a job package (FR-31)."""

import html as html_module
import io
import json
import re
from datetime import date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from pts.db.tables import Job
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


def confirmation(client, data=None) -> str:
    data = data or (TESTDATA / "job-package.xlsx").read_bytes()
    value = re.search(r'name="data" value="([^"]*)"', preview(client, data))[1]
    return html_module.unescape(value)


def job_numbers(settings) -> list[str]:
    engine = create_engine(f"sqlite:///{settings.database_path}")
    with Session(engine) as session:
        numbers = list(session.scalars(select(Job.drawing_number).order_by(Job.job_id)))
    engine.dispose()
    return numbers


def test_fr31_confirming_creates_all_rows_that_are_not_skipped(client, settings):
    data = confirmation(client)
    response = client.post("/jobbpakke/opprett", data={"data": data})
    assert "3 jobber er opprettet. 1 rad ble hoppet over." in response.text
    assert job_numbers(settings)[17:] == ["DEMO-5001", "DEMO-5002", "DEMO-1001"]
    assert "DEMO-5002" in client.get("/jobber").text
    # The same preview sent again creates nothing.
    again = client.post("/jobbpakke/opprett", data={"data": data}).text
    assert "PTS er endret siden den ble laget" in again
    assert len(job_numbers(settings)) == 20


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d.update(supplier=99),
        lambda d: d["rows"][-1].__setitem__(0, ""),
        lambda d: d["rows"][-1].__setitem__(4, "snart"),
        lambda d: d["rows"][-1].pop(),
        lambda d: d.update(rows=[]),
        lambda d: d.update(rows=d["rows"] * 200),
    ],
    ids=["supplier", "empty-room", "bad-date", "short-row", "no-rows", "too-many"],
)
def test_fr31_all_or_nothing_when_the_carried_rows_are_wrong(client, settings, change):
    data = json.loads(confirmation(client))
    change(data)
    html = client.post("/jobbpakke/opprett", data={"data": json.dumps(data)}).text
    assert "Ingen jobber ble opprettet." in html
    assert len(job_numbers(settings)) == 17


@pytest.mark.parametrize("data", ["", "x", "[1]", '{"supplier": 1}', "[" * 100000])
def test_fr31_anything_else_creates_nothing(client, settings, data):
    assert (
        "Ingen jobber ble opprettet." in client.post("/jobbpakke/opprett", data={"data": data}).text
    )
    assert len(job_numbers(settings)) == 17


def test_fr31_the_largest_package_can_be_confirmed(client, settings):
    wide = "𝔸"  # four bytes, twelve when percent-encoded
    rows = [
        [wide * 50, wide * 50, f"{n:05}" + wide * 45, wide * 10, "18.12.2026"] for n in range(500)
    ]
    data = confirmation(client, package(rows))
    html = client.post("/jobbpakke/opprett", data={"data": data}).text
    assert "500 jobber er opprettet." in html
    assert len(job_numbers(settings)) == 517


def test_fr31_the_created_jobs_hold_the_previewed_values(client, settings):
    rows = [['01"&<', None, "DEMO-<7>", "B&", "18.12.2026"]]
    client.post("/jobbpakke/opprett", data={"data": confirmation(client, package(rows))})
    engine = create_engine(f"sqlite:///{settings.database_path}")
    with Session(engine) as session:
        job = session.get(Job, "PTS-0018")
        stored = (job.room, job.area, job.drawing_number, job.revision, job.supplier_id)
        assert stored == ('01"&<', None, "DEMO-<7>", "B&", 1)
        assert (job.due_date, job.stopped, job.created_by) == (
            date(2026, 12, 18),
            False,
            "Planlegger (demo)",
        )
    engine.dispose()

"""Story 7.3: the planner decides conflict fields (FR-15b, AD-14, AD-15)."""

import html as html_module
import io
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy import select

from pts.db.tables import HistoryEntry, Job
from pts.services.exports import generate_supplier_file
from pts.services.seed import ALFA, reset_database
from pts.web.app import create_app

ORIGIN = "http://127.0.0.1"
TESTDATA = Path(__file__).resolve().parents[2] / "testdata"
VIEW = "/importer/1"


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


def upload(client, data: bytes | None = None) -> str:
    data = data or (TESTDATA / "valid.xlsx").read_bytes()
    return client.post("/importer", files={"fil": ("f.xlsx", data)}).text


def by_hand(client, job_id: str, **change) -> None:
    url = f"/jobber/{job_id}/oppdater"
    seen = re.search(r'name="seen" value="(\d+)"', client.get(url).text)[1]
    assert "Jobben er oppdatert" in client.post(url, data={"seen": seen, **change}).text


def choices(page: str, answer: str) -> dict[str, str]:
    """The choice form with every conflict answered the same way."""
    sent = {}
    for name, seen in re.findall(r'name="sett-([^"]+)" value="([^"]*)"', page):
        sent |= {f"sett-{name}": html_module.unescape(seen), f"valg-{name}": answer}
    return sent


def choose(client, answer: str) -> str:
    return client.post(f"{VIEW}/valg", data=choices(client.get(VIEW).text, answer)).text


def approve(client, page: str | None = None) -> str:
    page = page or client.get(VIEW).text
    seen = re.search(r'name="fingerprint" value="([0-9a-f]+)"', page)
    sent = {"fingerprint": seen[1] if seen else "0"}
    return client.post(f"{VIEW}/godkjenn", data=sent).text


def job(app, job_id="PTS-0001"):
    with app.state.sessions() as session:
        found = session.get(Job, job_id)
        history = session.scalars(
            select(HistoryEntry)
            .where(HistoryEntry.job_id == job_id, HistoryEntry.source == "import")
            .order_by(HistoryEntry.seq)
        )
        return found, [(e.field, e.old_value, e.new_value) for e in history]


def conflict(client) -> str:
    """valid.xlsx sets Kontrollert 23.11 on PTS-0001; by hand it is 20.11 after the export."""
    by_hand(client, "PTS-0001", inspected="20.11.2026")
    return upload(client)


def test_fr15b_a_conflict_is_shown_first_without_a_preselection(client):
    page = conflict(client)
    assert page.index('id="conflicts"') < page.index('id="filter"')
    assert "PTS-0001 · Kontrollert" in page and "i PTS «20.11.2026», i fila «23.11.2026»" in page
    assert "W15:" in page and "uavklart konflikt" in page and "checked" not in page
    assert "Godkjenn import (1 igjen å avgjøre)" in page and f"{VIEW}/godkjenn" not in page
    assert 'id="conflicts"' in client.get(f"{VIEW}?vis=rejected").text


@pytest.mark.parametrize(
    ("answer", "value", "written"),
    [("fil", "2026-11-23", True), ("pts", "2026-11-20", False)],
)
def test_fr15b_only_use_file_value_is_applied_and_the_log_keeps_the_choice(
    client, app, answer, value, written
):
    conflict(client)
    page = choose(client, answer)
    assert "Valgene er lagret." in page and "checked" in page and f"{VIEW}/godkjenn" in page
    approve(client, page)
    found, history = job(app)
    assert str(found.inspected) == value
    assert (("inspected", "2026-11-20", "2026-11-23") in history) is written
    log = client.get("/importlogg/1").text
    chosen = "Valgt: verdien fra fila." if written else "Valgt: verdien i PTS."
    assert chosen in log and "Lagre valgene" not in log and 'type="radio"' not in log


def test_fr15b_a_choice_is_reset_when_the_value_changes_again(client, app):
    conflict(client)
    stale = choices(client.get(VIEW).text, "fil")
    old_view = choose(client, "fil")
    by_hand(client, "PTS-0001", inspected="19.11.2026")
    page = client.get(VIEW).text
    assert "Ikke avgjort." in page and "checked" not in page and f"{VIEW}/godkjenn" not in page
    assert "Velg på nytt" in client.post(f"{VIEW}/valg", data=stale).text
    approve(client, old_view)
    assert str(job(app)[0].inspected) == "2026-11-19"
    by_hand(client, "PTS-0001", inspected="20.11.2026")  # back to the value once chosen on
    assert "Ikke avgjort." in client.get(VIEW).text


def stopped_file(client, app) -> bytes:
    """A file that stops PTS-0001 for «Annet» with a comment, against a comment of the export."""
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
    return saved.getvalue()


@pytest.mark.parametrize(
    ("answer", "expected"),
    [("fil", (True, "other", "new")), ("pts", (False, None, None))],
)
def test_r2_stoppet_reason_and_comment_are_one_decision(client, app, answer, expected):
    data = stopped_file(client, app)
    by_hand(client, "PTS-0001", comment="")
    page = upload(client, data)
    assert "PTS-0001 · Stoppet, årsak til stopp og kommentar" in page
    assert page.count("<fieldset") == 1
    approve(client, choose(client, answer))
    found = job(app)[0]
    assert (found.stopped, found.stop_reason, found.comment) == expected


def test_fr15a_a_kept_value_says_it_is_kept(client):
    by_hand(client, "PTS-0005", inspected="20.11.2026")
    page = upload(client)
    assert "Kontrollert: PTS-verdien «20.11.2026» beholdes" in page
    assert 'id="conflicts"' not in page


def test_fr15b_a_malformed_choice_stores_nothing(client, app):
    conflict(client)
    real = choices(client.get(VIEW).text, "ja")  # a real `seen`, a wrong answer
    for sent in (real, {"valg-2-inspected": "fil"}, {"valg-x-y": "fil"}):
        assert client.post(f"{VIEW}/valg", data=sent).status_code == 200
    assert "Ikke avgjort." in client.get(VIEW).text
    assert client.post("/importer/9/valg", data={}).status_code == 404


def test_fr15b_approval_waits_for_every_choice_and_a_late_choice_shows_the_decision(client, app):
    by_hand(client, "PTS-0001", inspected="20.11.2026")
    by_hand(client, "PTS-0002", welded="20.11.2026")
    page = upload(client)
    assert "Godkjenn import (2 igjen å avgjøre)" in page
    sent = choices(page, "fil")
    first = {name: value for name, value in sent.items() if name.endswith("inspected")}
    page = client.post(f"{VIEW}/valg", data=first).text
    assert "Godkjenn import (1 igjen å avgjøre)" in page and f"{VIEW}/godkjenn" not in page
    page = client.post(f"{VIEW}/valg", data=sent).text
    assert f"{VIEW}/godkjenn" in page and 'id="unsaved-choices"' in page
    approve(client, page)
    assert "Importen er godkjent" in client.post(f"{VIEW}/valg", data=sent).text


def test_fr21_a_rejected_import_logs_an_undecided_conflict(client):
    conflict(client)
    client.post(f"{VIEW}/avvis")
    assert "Ikke avgjort." in client.get("/importlogg/1").text


def test_fr15b_many_decisions_can_be_saved_at_once(client):
    conflict(client)
    many = {f"valg-{n}-inspected": "fil" for n in range(2, 1502)}
    many |= {f"sett-{n}-inspected": "x" for n in range(2, 1502)}
    assert client.post(f"{VIEW}/valg", data=many).status_code == 200

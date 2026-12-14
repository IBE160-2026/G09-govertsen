"""FR-15a, FR-17, AD-2, AD-3, AD-11, AD-14: Endringsvisning, one test per row of the
Story 3.4 I/O matrix, the UX section order and the 500-row timing."""

import html as html_module
import re
import time
from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy import select

from pts.clock import Clock
from pts.db.tables import Base, ImportCell, Job
from pts.domain.fields import FIELDS_BY_KEY
from pts.domain.file_checks import MAX_JOB_ROWS
from pts.excel import texts as excel_texts
from pts.excel.writer import set_cell
from pts.services.exports import export_file_path, generate_supplier_file
from pts.services.jobs import create_job, register_new_revision
from pts.services.seed import ALFA, DEMO_TODAY, GAMMA, reset_database
from pts.web.app import create_app

BASE = "http://127.0.0.1:8000"
ORIGIN = {"origin": BASE}
TESTDATA = Path(__file__).resolve().parents[2] / "testdata"
ACCEPTED = (
    "Fila «valid.xlsx» er lastet opp og venter på gjennomgang: 6 jobbrader fra eksport "
    "EXP-20261120-0003 (Leverandør Alfa)."
)
# The supplier updates of `valid.xlsx` as in testdata/README.md, shown on screen:
# (job, field, I PTS nå, I fila).
VALID_CHANGES = [
    ("PTS-0001", "Kontrollert", "–", "23.11.2026"),
    ("PTS-0002", "Sveiset", "–", "24.11.2026"),
    ("PTS-0002", "Vekt (kg)", "–", "64,5"),
    ("PTS-0003", "Material", "–", "21.11.2026"),
    ("PTS-0003", "Forventet dato levert", "–", "16.12.2026"),
    ("PTS-0004", "Malt", "–", "25.11.2026"),
    ("PTS-0004", "Kommentar / avviksbeskrivelse", "–", "Klar for sluttkontroll i uke 49."),
]
SECTIONS = ("rejected", "warnings", "changes", "unchanged")
FILTERS = {
    "alle": {"rejected", "warnings", "changes", "unchanged"},
    "endret": {"changes"},
    "avvist": {"rejected"},
    "advarsler": {"warnings"},
}


@pytest.fixture
def app(settings):
    reset_database(settings)
    app = create_app(settings)
    yield app
    app.state.sessions.kw["bind"].dispose()


@pytest.fixture
def client(app):
    return TestClient(app, base_url=BASE)


def upload(client, name: str, data: bytes | None = None, follow_redirects: bool = True):
    data = (TESTDATA / name).read_bytes() if data is None else data
    return client.post(
        "/importer", files={"fil": (name, data)}, headers=ORIGIN, follow_redirects=follow_redirects
    )


def view_url(client, name: str = "valid.xlsx") -> str:
    """Upload an example file and return its change view's path."""
    response = upload(client, name)
    assert response.status_code == 200
    assert re.fullmatch(r"/importer/[0-9]+", response.url.path), response.url
    return response.url.path


def text(fragment: str) -> str:
    return html_module.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", fragment))).strip()


def section(html: str, section_id: str) -> str | None:
    match = re.search(rf'<section[^>]* id="{section_id}"[^>]*>(.*?)</section>', html, re.S)
    return match.group(1) if match else None


def status(html: str) -> str | None:
    match = re.search(r'<p class="status" role="status">([^<]*)</p>', html)
    return html_module.unescape(match.group(1)) if match else None


def header(html: str) -> dict[str, str]:
    match = re.search(r'<dl class="card section details" id="change-header">(.*?)</dl>', html, re.S)
    assert match, "no header"
    return {
        text(label): text(value)
        for label, value in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", match.group(1), re.S)
    }


def summary(html: str) -> list[str]:
    return [
        text(item)
        for item in re.findall(r"<li class=\"card\">(.*?)</li>", section(html, "summary"), re.S)
    ]


def change_rows(html: str) -> list[tuple[str, ...]]:
    """(job, field, I PTS nå, I fila) per row of the changes table; the job is carried down."""
    rows, job = [], None
    for row in re.findall(r"<tr>(.*?)</tr>", section(html, "changes") or "", re.S):
        cells = [text(cell) for cell in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)]
        if cells == ["Jobb", "Felt", "I PTS nå", "I fila"]:
            continue
        if len(cells) == 1:  # the job's warnings
            continue
        if len(cells) == 4:
            job, cells = cells[0], cells[1:]
        rows.append((job, *cells))
    return rows


def unchanged(html: str) -> list[str]:
    return [text(item) for item in re.findall(r"<li>(.*?)</li>", section(html, "unchanged"), re.S)]


def filters(html: str) -> list[tuple[str, str, bool]]:
    """(label, href, current) per filter link."""
    nav = re.search(
        r'<nav class="section filter" id="filter" aria-label="Vis">(.*?)</nav>', html, re.S
    )
    assert nav, "no filter"
    return [
        (text(label), html_module.unescape(href), bool(current))
        for href, current, label in re.findall(
            r'<a class="button" href="([^"]+)"( aria-current="true")?>(.*?)</a>', nav.group(1)
        )
    ]


def job_data(app) -> dict:
    """Every table but the import tables, as plain tuples."""
    with app.state.sessions() as session:
        return {
            table.name: sorted(tuple(row) for row in session.execute(select(table)))
            for table in Base.metadata.sorted_tables
            if table.name not in ("pending_import", "import_cell")
        }


def test_valid_change_view(client):
    """VALID and the acceptance criterion: each supplier-changed cell shows the PTS value and
    the file value, unchanged jobs are listed, and the summary counts match."""
    html = client.get(view_url(client)).text
    assert "<h1>Endringsvisning</h1>" in html
    assert "<title>Endringsvisning – PTS</title>" in html
    shown = header(html)
    assert list(shown) == ["Fil", "Leverandør", "Eksport-ID", "Lastet opp"]
    assert shown["Fil"] == "valid.xlsx"
    assert shown["Leverandør"] == "Leverandør Alfa"
    assert shown["Eksport-ID"] == "EXP-20261120-0003"
    assert re.fullmatch(r"[0-9]{2}\.[0-9]{2}\.[0-9]{4} [0-9]{2}:[0-9]{2}", shown["Lastet opp"])
    assert summary(html) == [
        "4 endrede jobber",
        "2 uendrede jobber",
        "0 avviste rader",
        "0 advarsler",
    ]
    assert change_rows(html) == VALID_CHANGES
    assert len({job for job, *_ in change_rows(html)}) == 4  # the count equals the list
    assert unchanged(html) == ["PTS-0005", "PTS-0006"]
    assert text(section(html, "unchanged")).startswith("Ingen endring ")
    assert re.search(r'<a href="/jobber/PTS-0002">PTS-0002</a>', section(html, "changes"))


def test_the_readme_states_the_shown_changes():
    readme = (TESTDATA / "README.md").read_text(encoding="utf-8")
    for job, field, _, _ in VALID_CHANGES:
        assert f"| `{job}` | {field} | empty |" in readme, (job, field)
    assert "`PTS-0005` and `PTS-0006`\nhave no changes" in readme


def test_ux_section_order(client):
    """Header, summary, filter, rejected rows, warnings, changes per job, no change."""
    html = client.get(view_url(client)).text
    marks = [
        'id="change-header"',
        'id="summary"',
        'id="filter"',
        'id="rejected"',
        'id="warnings"',
        'id="changes"',
        'id="unchanged"',
    ]
    positions = [html.index(mark) for mark in marks]
    assert positions == sorted(positions)
    titles = re.findall(r'<h2[^>]*id="[a-z]+-title"[^>]*>([^<]*)</h2>', html)
    assert titles == ["Sammendrag", "Avviste rader", "Advarsler", "Endringer", "Ingen endring"]
    # The Importer menu item is marked as the current section.
    assert '<a href="/importer" aria-current="true">Importer</a>' in html


def test_after_upload_redirects_to_the_change_view_with_the_status(client):
    """AFTER_UPLOAD."""
    response = upload(client, "valid.xlsx", follow_redirects=False)
    assert response.status_code == 303
    match = re.fullmatch(r"/importer/([0-9]+)\?lastet=1", response.headers["location"])
    assert match, response.headers["location"]
    page = client.get(response.headers["location"]).text
    assert status(page) == ACCEPTED
    assert 'role="alert"' not in page
    assert status(client.get(f"/importer/{match.group(1)}").text) is None  # reload: no status


def test_links_from_the_importer_list_and_the_refusal(client):
    """LINKS."""
    url = view_url(client)
    import_id = url.rsplit("/", 1)[1]
    importer = client.get("/importer").text
    row = re.search(rf'<tr id="import-{import_id}">(.*?)</tr>', importer, re.S)
    assert row, "the pending import keeps its anchor"
    assert f'<a href="{url}">valid.xlsx</a>' in row.group(1)
    refused = upload(client, "valid.xlsx").text
    assert f'<a href="{url}">Se importen som venter</a>' in refused
    assert client.get(url).status_code == 200


@pytest.mark.parametrize(
    "value, shown",
    [
        ("endret", "endret"),
        ("avvist", "avvist"),
        ("advarsler", "advarsler"),
        ("alle", "alle"),
        (None, "alle"),
        ("ukjent", "alle"),
        ("", "alle"),
        ("ENDRET", "alle"),
    ],
)
def test_filter(client, value, shown):
    """FILTER: only that section's content shows and the filter is marked."""
    url = view_url(client)
    params = {} if value is None else {"vis": value}
    html = client.get(url, params=params).text
    assert {name for name in SECTIONS if section(html, name) is not None} == FILTERS[shown]
    labels = {"alle": "Alle", "endret": "Endret", "avvist": "Avvist", "advarsler": "Advarsler"}
    assert filters(html) == [
        (
            label,
            url if key == "alle" else f"{url}?vis={key}",
            key == shown,
        )
        for key, label in labels.items()
    ]
    # Header and summary show under every filter.
    assert header(html)["Eksport-ID"] == "EXP-20261120-0003"
    assert summary(html)[0] == "4 endrede jobber"
    if shown == "endret":
        assert change_rows(html) == VALID_CHANGES


def test_empty_sections(client):
    """EMPTY_SECTIONS."""
    html = client.get(view_url(client)).text
    assert text(section(html, "rejected")) == "Avviste rader Ingen avviste rader."
    assert text(section(html, "warnings")) == "Advarsler Ingen advarsler."
    assert 'class="empty-text"' in section(html, "rejected")
    # Warnings are never collapsed.
    assert "<details" not in html


def test_no_changes_and_no_unchanged_jobs_have_short_texts(client, xlsx_files):
    """An import whose every job changes: «Ingen endring» says so; an import with no
    changes: «Endringer» says so."""
    reused = client.get(view_url(client, "reused-export.xlsx")).text
    assert summary(reused)[:2] == ["1 endret jobb", "2 uendrede jobber"]
    assert change_rows(reused) == [("PTS-0007", "Kontrollert", "–", "18.11.2026")]

    def fill_every_row(sheet):
        for row in range(2, sheet.max_row + 1):
            set_cell(sheet.cell(row=row, column=_column(sheet, "Sveiset")), date(2026, 11, 26))

    data = xlsx_files.edit(xlsx_files.example("valid.xlsx"), fill_every_row)
    # No job has 26.11.2026 as its welded date, so every job has a write.
    html = client.get(upload(client, "x.xlsx", data).url.path).text
    assert summary(html)[:2] == ["6 endrede jobber", "0 uendrede jobber"]
    assert text(section(html, "unchanged")) == "Ingen endring Alle jobbene i fila har endringer."


def test_no_compared_job_gives_neutral_texts(client, xlsx_files):
    """No matched row: neither «Endringer» nor «Ingen endring» claims anything about jobs."""
    data = xlsx_files.workbook([xlsx_files.job_row("PTS-0099")])
    html = client.get(upload(client, "x.xlsx", data).url.path).text
    assert summary(html)[:2] == ["0 endrede jobber", "0 uendrede jobber"]
    assert text(section(html, "changes")) == "Endringer Ingen endringer."
    assert text(section(html, "unchanged")) == "Ingen endring Ingen jobber å vise."


def test_pts_value_shown_next_to_the_file_value(client, xlsx_files):
    """«I PTS nå» shows an exported value in screen format: PTS-0001 was exported with
    Vekt 125.5 and PTS-0004 with Kontrollert 10.11.2026 (seed); the file changes both."""
    job_id_label = FIELDS_BY_KEY["job_id"].label

    def change(sheet):
        rows = {
            sheet.cell(row=row, column=_column(sheet, job_id_label)).value: row
            for row in range(2, sheet.max_row + 1)
        }
        set_cell(
            sheet.cell(row=rows["PTS-0001"], column=_column(sheet, "Vekt (kg)")), Decimal("130")
        )
        set_cell(
            sheet.cell(row=rows["PTS-0004"], column=_column(sheet, "Kontrollert")),
            date(2026, 11, 20),
        )

    data = xlsx_files.edit(xlsx_files.example("valid.xlsx"), change)
    rows = change_rows(client.get(upload(client, "x.xlsx", data).url.path).text)
    assert [row for row in rows if row[0] in ("PTS-0001", "PTS-0004")] == [
        ("PTS-0001", "Kontrollert", "–", "23.11.2026"),
        ("PTS-0001", "Vekt (kg)", "125,5", "130"),
        ("PTS-0004", "Kontrollert", "10.11.2026", "20.11.2026"),
        ("PTS-0004", "Malt", "–", "25.11.2026"),
        ("PTS-0004", "Kommentar / avviksbeskrivelse", "–", "Klar for sluttkontroll i uke 49."),
    ]


def _column(sheet, label: str) -> int:
    return next(cell.column for cell in sheet[1] if cell.value == label)


@pytest.mark.parametrize(
    "path",
    [
        "/importer/999",
        "/importer/abc",
        "/importer/0",
        "/importer/-1",
        "/importer/1.5",
        "/importer/" + "9" * 30,
    ],
)
def test_unknown_import_shows_the_404_page(client, path):
    """UNKNOWN."""
    view_url(client)  # one import exists
    response = client.get(path)
    assert response.status_code == 404
    assert "<h1>Siden finnes ikke</h1>" in response.text


def test_decided_import_has_no_live_view(app, client, approved_import):
    approved_id = approved_import(app.state.sessions, "EXP-20261113-0002")
    assert client.get(f"/importer/{approved_id}").status_code == 404


def test_live_view_follows_job_data(app, client):
    """LIVE: a job changed in PTS after the upload is shown as it is now."""
    url = view_url(client)
    with app.state.sessions() as session, session.begin():
        session.get(Job, "PTS-0001").inspected = date(2026, 11, 23)  # now equals the file
    html = client.get(url).text
    assert [row for row in change_rows(html) if row[0] == "PTS-0001"] == []
    assert unchanged(html) == ["PTS-0001", "PTS-0005", "PTS-0006"]
    assert summary(html)[:2] == ["3 endrede jobber", "3 uendrede jobber"]


EXAMPLES = sorted(path.name for path in TESTDATA.iterdir() if path.suffix in (".xlsx", ".csv"))


@pytest.mark.parametrize("name", EXAMPLES)
def test_no_change_to_job_data(app, client, name):
    """NO_CHANGE: every view of every example file leaves the job data as it was."""
    before = job_data(app)
    response = upload(client, name)
    assert response.status_code == 200
    if re.fullmatch(r"/importer/[0-9]+", response.url.path):
        for value in (None, *FILTERS):
            params = {} if value is None else {"vis": value}
            assert client.get(response.url.path, params=params).status_code == 200
    assert job_data(app) == before


def test_speed_500_rows_validated_and_shown_under_5_seconds(app, client, settings):
    """SPEED: 500 jobs exported and returned with a date in each row."""
    clock = Clock(DEMO_TODAY)
    with app.state.sessions() as session:
        existing = len(session.scalars(select(Job.job_id).where(Job.supplier_id == GAMMA)).all())
    with app.state.sessions() as session:
        for number in range(MAX_JOB_ROWS - existing):
            create_job(
                session,
                {
                    "room": f"{number % 900 + 100:04d}",
                    "area": "Område C",
                    "drawing_number": f"DEMO-9{number:03d}",
                    "revision": "A",
                    "supplier": str(GAMMA),
                    "due_date": "18.12.2026",
                },
                "Test",
            )
    with app.state.sessions() as session:
        export = generate_supplier_file(session, GAMMA, settings, clock, "Test")
    assert export.job_count == MAX_JOB_ROWS
    with app.state.sessions() as session:
        path = export_file_path(session, settings, export.export_id)
    workbook = load_workbook(path)
    sheet = workbook[excel_texts.JOBS_SHEET]
    column = _column(sheet, "Material")
    for row in range(2, sheet.max_row + 1):
        set_cell(sheet.cell(row=row, column=column), DEMO_TODAY)
    stream = BytesIO()
    workbook.save(stream)
    data = stream.getvalue()

    start = time.perf_counter()
    response = upload(client, "gamma.xlsx", data)
    elapsed = time.perf_counter() - start

    assert response.status_code == 200
    assert summary(response.text)[:3] == [
        "500 endrede jobber",
        "0 uendrede jobber",
        "0 avviste rader",
    ]
    assert len(change_rows(response.text)) == MAX_JOB_ROWS
    assert elapsed < 5, f"{elapsed:.2f} s"


def rejected(html: str) -> list[str]:
    """The text of each rejected row, with its rules."""
    found = section(html, "rejected")
    return [text(item) for item in re.findall(r"<li>\s*(<strong>.*?</ul>)\s*</li>", found, re.S)]


# Story 3.5: what «Avviste rader» says for each example file of the row rules.
REJECTED_TEXTS = {
    "invalid-stopped.xlsx": [
        "PTS-0001 R1 Stoppet har verdien «Kanskje». Bruk Ja, Nei eller tom celle.",
        "PTS-0002 R2 Stoppet er Ja, men årsak til stopp mangler.",
    ],
    "invalid-date.xlsx": [
        "PTS-0001 R5 Kontrollert har verdien «neste uke», som ikke er en gyldig dato. "
        "Bruk dd.mm.åååå, år 2000–2099."
    ],
    "invalid-weight.xlsx": [
        "PTS-0002 R8 Vekt (kg) «64,5» er lagret som tekst. Skriv et tall større enn 0.",
        "PTS-0003 R8 Vekt (kg) er 0. Den må være større enn 0.",
        "PTS-0004 R8 Vekt (kg) er -5. Den må være større enn 0.",
    ],
    "invalid-comment.xlsx": ["PTS-0001 R9 Kommentaren har 1007 tegn. Maks er 1000."],
    "unknown-job.xlsx": ["PTS-9999 R6 Jobben finnes ikke i PTS."],
    "duplicate-job-id.xlsx": [
        "PTS-0005 (rad 6) R7 Jobb-ID står på flere rader (rad 6 og 7).",
        "PTS-0005 (rad 7) R7 Jobb-ID står på flere rader (rad 6 og 7).",
    ],
}


@pytest.mark.parametrize("name", REJECTED_TEXTS)
def test_nfr6_rejected_rows_name_the_job_the_rule_and_the_problem(client, name):
    html = client.get(view_url(client, name)).text
    expected = REJECTED_TEXTS[name]
    assert rejected(html) == expected
    label = "avvist rad" if len(expected) == 1 else "avviste rader"
    assert summary(html)[2] == f"{len(expected)} {label}"
    assert "Disse radene importeres ikke." in text(section(html, "rejected"))
    # A rejected job is in no other section.
    for row in expected:
        job_id = row.split()[0]
        assert job_id not in unchanged(html)
        assert job_id not in [change[0] for change in change_rows(html)]


def test_unchanged_text_when_the_other_rows_are_rejected(client, xlsx_files):
    data = xlsx_files.workbook(
        [xlsx_files.job_row("PTS-0001", weight=0), xlsx_files.job_row("PTS-0002", material="x")]
    )
    html = client.get(upload(client, "x.xlsx", data).url.path).text
    assert text(section(html, "unchanged")) == "Ingen endring Ingen jobber å vise."


def test_a_row_without_a_job_id_and_file_text_is_escaped(client, xlsx_files):
    data = xlsx_files.workbook([xlsx_files.job_row(None, stopped="<b>x</b>")])
    html = client.get(upload(client, "x.xlsx", data).url.path).text
    assert "<b>x</b>" not in html
    assert rejected(html) == [
        "Uten Jobb-ID (rad 2) R1 Stoppet har verdien «<b>x</b>». Bruk Ja, Nei eller tom celle. "
        "R6 Raden har ingen lesbar Jobb-ID."
    ]


def test_a_job_moved_to_another_supplier_after_upload_is_r6(app, client):
    """SUPPLIER_MOVED: the next view rejects the row."""
    url = view_url(client)
    with app.state.sessions() as session, session.begin():
        session.get(Job, "PTS-0005").supplier_id = GAMMA
    html = client.get(url).text
    assert rejected(html) == ["PTS-0005 R6 Jobben tilhører ikke Leverandør Alfa."]
    assert unchanged(html) == ["PTS-0006"]


def test_a_job_created_after_the_export_is_r6(app, client, xlsx_files):
    """NOT_EXPORTED."""
    with app.state.sessions() as session:
        job_id = create_job(
            session,
            {
                "room": "0101",
                "area": "",
                "drawing_number": "DEMO-1099",
                "revision": "A",
                "supplier": str(ALFA),
                "due_date": "18.12.2026",
            },
            "Tester",
        )
    data = xlsx_files.workbook([xlsx_files.job_row(job_id)])
    html = client.get(upload(client, "x.xlsx", data).url.path).text
    assert rejected(html) == [f"{job_id} R6 Jobben var ikke med i eksporten som fila kommer fra."]


def test_unchanged_text_when_some_jobs_change_and_other_rows_are_rejected(client, xlsx_files):
    data = xlsx_files.workbook(
        [xlsx_files.job_row("PTS-0001", weight=5), xlsx_files.job_row("PTS-0002", weight=0)]
    )
    html = client.get(upload(client, "x.xlsx", data).url.path).text
    assert summary(html)[:3] == ["1 endret jobb", "0 uendrede jobber", "1 avvist rad"]
    assert text(section(html, "unchanged")) == "Ingen endring Ingen jobber uten endring."


def warned(html: str) -> list[str]:
    return [text(item) for item in re.findall(r"<li>(.*?)</li>", section(html, "warnings"), re.S)]


W8_TEXT = "PTS-0008 W8 Fila har revisjon «B», men gjeldende revisjon er «C»."
# Story 3.6: what «Advarsler» says for each example file of the warnings.
WARNING_TEXTS = {
    "revision-mismatch.xlsx": [W8_TEXT],
    "reused-export.xlsx": [W8_TEXT],
    "locked-field-changed.xlsx": [
        "PTS-0001 W10 Rom er endret fra «0101» til «0102». Den nye verdien tas ikke inn.",
        "PTS-0001 W10 Frist er endret fra «04.12.2026» til «18.12.2026». "
        "Den nye verdien tas ikke inn.",
    ],
    "delay.xlsx": ["PTS-0003 W11 Forventet dato levert 22.12.2026 er etter fristen 18.12.2026."],
}


@pytest.mark.parametrize("name", WARNING_TEXTS)
def test_nfr6_warnings_name_the_job_the_rule_and_the_values(client, name):
    html = client.get(view_url(client, name)).text
    expected = WARNING_TEXTS[name]
    assert warned(html) == expected
    label = "advarsel" if len(expected) == 1 else "advarsler"
    assert summary(html)[3] == f"{len(expected)} {label}"
    assert summary(html)[2] == "0 avviste rader"


def test_a_job_with_warnings_and_changes_shows_both_in_both_filters(client):
    url = view_url(client, "delay.xlsx")
    for shown in ("alle", "endret", "advarsler"):
        html = client.get(url, params={"vis": shown}).text
        changes = text(section(html, "changes"))
        assert [row[0] for row in change_rows(html)] == ["PTS-0003"], shown
        assert "W11 Forventet dato levert 22.12.2026 er etter fristen 18.12.2026." in changes


def test_the_warning_filter_shows_only_the_warned_jobs_changes(client, xlsx_files):
    def add_a_change(sheet):
        headers = [cell.value for cell in sheet[1]]
        sheet.cell(row=2, column=headers.index("Kontrollert") + 1, value="23.11.2026")

    data = xlsx_files.edit(xlsx_files.example("delay.xlsx"), add_a_change)
    url = upload(client, "x.xlsx", data).url.path
    html = client.get(url).text
    assert [row[0] for row in change_rows(html)] == ["PTS-0001", "PTS-0003"]
    html = client.get(url, params={"vis": "advarsler"}).text
    assert [row[0] for row in change_rows(html)] == ["PTS-0003"]


def test_the_warning_filter_without_warned_changes_shows_no_changes_section(client):
    html = client.get(view_url(client, "locked-field-changed.xlsx"), params={"vis": "advarsler"})
    assert section(html.text, "changes") is None
    assert len(warned(html.text)) == 2


def test_a_revision_registered_after_upload_is_warned(app, client):
    """REVISED_LATER and FR-16: W8 follows the current revision; the stored cell stays."""
    url = view_url(client)
    assert warned(client.get(url).text) == []
    with app.state.sessions() as session:
        register_new_revision(session, "PTS-0001", "D", "Tester")
    html = client.get(url).text
    assert warned(html) == ["PTS-0001 W8 Fila har revisjon «A», men gjeldende revisjon er «D»."]
    with app.state.sessions() as session:
        stored = session.scalars(
            select(ImportCell.value).where(
                ImportCell.field == "revision", ImportCell.row_number == 2
            )
        ).all()
    assert stored == ["A"]


def test_fr30_the_ignored_reason_is_said_and_not_counted(client, xlsx_files):
    data = xlsx_files.workbook(
        [xlsx_files.job_row("PTS-0001", stopped="Nei", stop_reason="Tegningsfeil")]
    )
    html = client.get(upload(client, "x.xlsx", data).url.path).text
    note = "PTS-0001 Årsak til stopp i fila tas ikke med, fordi Stoppet er Nei."
    assert note in warned(html)
    count = len(warned(html)) - 1  # every item but the note is a warning
    assert summary(html)[3].split()[0] == str(count)
    assert "Årsak til stopp" not in text(section(html, "changes"))


def test_the_job_id_cell_spans_the_warning_row_too(client):
    html = client.get(view_url(client, "delay.xlsx")).text
    bodies = re.findall(r"<tbody>(.*?)</tbody>", section(html, "changes"), re.S)
    assert bodies
    for body in bodies:
        assert re.findall(r'rowspan="([0-9]+)"', body) == [str(body.count("<tr"))]


def test_an_ignored_reason_alone_is_no_warning(client, xlsx_files):
    """A file as exported but for the reason: no «Ingen advarsler.» above the note."""

    def add_a_reason(sheet):
        headers = [cell.value for cell in sheet[1]]
        sheet.cell(row=2, column=headers.index("Årsak til stopp") + 1, value="Tegningsfeil")

    data = xlsx_files.edit(xlsx_files.example("valid.xlsx"), add_a_reason)
    html = client.get(upload(client, "x.xlsx", data).url.path).text
    assert warned(html) == ["PTS-0001 Årsak til stopp i fila tas ikke med, fordi Stoppet er Nei."]
    assert "Ingen advarsler." not in text(section(html, "warnings"))
    assert summary(html)[3] == "0 advarsler"


def test_a_rejected_row_is_listed_with_its_warning(client, xlsx_files):
    """REJECTED, and R7 rows are told apart by their row numbers."""

    def change(sheet):
        headers = [cell.value for cell in sheet[1]]
        sheet.cell(row=2, column=headers.index("Revisjon") + 1, value="Z")
        for index in range(1, len(headers) + 1):
            sheet.cell(row=3, column=index).value = sheet.cell(row=2, column=index).value

    data = xlsx_files.edit(xlsx_files.example("valid.xlsx"), change)
    html = client.get(upload(client, "x.xlsx", data).url.path).text
    assert len(rejected(html)) == 2
    assert [line.split(" Fila")[0].split(" Revisjon")[0] for line in warned(html)] == [
        "PTS-0001 (rad 2) W8",
        "PTS-0001 (rad 2) W10",
        "PTS-0001 (rad 3) W8",
        "PTS-0001 (rad 3) W10",
        "PTS-0002 W13 Jobben mangler i fila. Den endres ikke.",  # its row was written over
    ]
    assert summary(html)[2:] == ["2 avviste rader", "5 advarsler"]

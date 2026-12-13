"""FR-11, FR-12, AD-8, AD-10, AD-11: the Importer screen, one test per file check, the
pending imports and the one-pending refusal. The change view itself is tested in
`test_change_view_page.py`."""

import html as html_module
import re
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from fastapi.testclient import TestClient

from pts.domain.file_checks import (
    MACRO,
    MAX_FILE_BYTES,
    MAX_JOB_ROWS,
    MAX_UNCOMPRESSED_BYTES,
    MISSING_EXPORT_ID,
    NO_JOB_ROWS,
    NOT_XLSX,
    UNREADABLE,
)
from pts.services.seed import BETA_EXPORT, reset_database
from pts.web.app import create_app
from pts.web.texts import FILE_PROBLEMS, NO_PENDING_IMPORTS

BASE = "http://127.0.0.1:8000"
ORIGIN = {"origin": BASE}
TESTDATA = Path(__file__).resolve().parents[2] / "testdata"
NOTHING_STORED = "Ingenting er lagret."
ACCEPTED = (
    "Fila «valid.xlsx» er lastet opp og venter på gjennomgang: 6 jobbrader fra eksport "
    "EXP-20261120-0003 (Leverandør Alfa)."
)
REUSED_ACCEPTED = (
    "Fila «reused-export.xlsx» er lastet opp og venter på gjennomgang: 3 jobbrader fra eksport "
    "EXP-20261113-0002 (Leverandør Beta)."
)
OLDER = (
    "F5: Fila er fra eksport EXP-20261106-0001, men siste eksport til Leverandør Alfa er "
    "EXP-20261120-0003."
)
ALREADY_APPROVED = "F5: Eksport EXP-20261113-0002 har allerede en godkjent import."
REFUSED = "Leverandør Alfa har allerede en import som venter. Godkjenn eller avvis den først."

# What the screen shows for each example file, as documented in testdata/README.md.
DOCUMENTED = {
    "valid.xlsx": [ACCEPTED],
    "not-xlsx.csv": ["F1: Fila er ikke en Excel-fil (.xlsx).", NOTHING_STORED],
    "wrong-template.xlsx": [
        "F2: Kolonnen «Sveiset» mangler.",
        "F3: Eksport-ID mangler.",
        NOTHING_STORED,
    ],
    "empty.xlsx": ["F4: Fila har ingen jobbrader.", NOTHING_STORED],
    "older-export.xlsx": [OLDER, NOTHING_STORED],
    "reused-export.xlsx": [REUSED_ACCEPTED],  # after a plain reset: no approved import
}
ACCEPTED_EXAMPLES = {"valid.xlsx", "reused-export.xlsx"}


@pytest.fixture
def app(settings):
    reset_database(settings)
    app = create_app(settings)
    yield app
    app.state.sessions.kw["bind"].dispose()


@pytest.fixture
def client(app):
    return TestClient(app, base_url=BASE)


def upload(client, name: str, data: bytes):
    return client.post("/importer", files={"fil": (name, data)}, headers=ORIGIN)


def alert(html: str) -> str:
    match = re.search(
        r'<div class="alert" role="alert" tabindex="-1" autofocus>(.*?)</div>', html, re.S
    )
    assert match, "no alert"
    return match.group(1)


def messages(html: str) -> list[str]:
    return [html_module.unescape(m) for m in re.findall(r"<li>([^<]*)</li>", alert(html))]


def stored(settings) -> list:
    folder = settings.upload_dir
    return list(folder.iterdir()) if folder.exists() else []


def assert_rejected(response, settings, expected: list[str]) -> None:
    assert response.status_code == 200
    assert messages(response.text) == expected
    assert NOTHING_STORED in alert(response.text)
    assert 'role="status"' not in response.text
    assert stored(settings) == []


def status(html: str) -> str | None:
    match = re.search(r'<p class="status" role="status">([^<]*)</p>', html)
    return html_module.unescape(match.group(1)) if match else None


def pending_rows(html: str) -> list[tuple[str, list[str]]]:
    """(row id, cell texts) of every row in the list of pending imports."""
    rows = re.findall(r'<tr id="([^"]+)">(.*?)</tr>', html, re.S)
    return [
        (
            row_id,
            [
                html_module.unescape(re.sub(r"<[^>]*>", "", cell).strip())
                for cell in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", cells, re.S)
            ],
        )
        for row_id, cells in rows
    ]


def pending_links(html: str) -> dict[str, str]:
    """Row id → the change-view link in that row of the list of pending imports."""
    return {
        row_id: re.search(r'<a href="([^"]+)">', cells).group(1)
        for row_id, cells in re.findall(r'<tr id="([^"]+)">(.*?)</tr>', html, re.S)
    }


def test_fr11_importer_has_an_xlsx_upload_field(client):
    response = client.get("/importer")
    assert response.status_code == 200
    html = response.text
    assert "<h1>Importer</h1>" in html
    assert 'enctype="multipart/form-data"' in html
    assert '<input id="field-file" name="fil" type="file" accept=".xlsx">' in html
    assert 'role="alert"' not in html
    assert "ikke bygget" not in html


def test_fr11_no_pending_imports_shows_a_short_text_and_the_upload_field(client):
    """LIST_EMPTY."""
    html = html_module.unescape(client.get("/importer").text)
    assert "<h2" in html and "Importer som venter</h2>" in html
    assert NO_PENDING_IMPORTS in html
    assert 'name="fil" type="file"' in html
    assert pending_rows(html) == []


@pytest.mark.parametrize("name", sorted(DOCUMENTED))
def test_fr27a_each_example_file_shows_the_result_in_the_readme(client, settings, name):
    readme = (TESTDATA / "README.md").read_text(encoding="utf-8")
    response = upload(client, name, (TESTDATA / name).read_bytes())
    assert response.status_code == 200
    for message in DOCUMENTED[name]:
        assert f"«{message}»" in readme, message
        assert message in html_module.unescape(response.text), message
    if name in ACCEPTED_EXAMPLES:
        assert '<p class="status" role="status">' in response.text
        assert 'role="alert"' not in response.text
        assert len(stored(settings)) == 1
        assert stored(settings)[0].name != name
    else:
        assert messages(response.text) == DOCUMENTED[name][:-1]
        assert stored(settings) == []


def test_accepted_upload_status(client, settings):
    response = upload(client, "valid.xlsx", (TESTDATA / "valid.xlsx").read_bytes())
    assert status(response.text) == ACCEPTED
    assert [path.read_bytes() for path in stored(settings)] == [
        (TESTDATA / "valid.xlsx").read_bytes()
    ]


def test_ad11_accepted_upload_redirects_and_lists_the_pending_import(client, settings):
    """ACCEPTED: POST, then 303 to the import's change view with the upload status; Importer
    lists the import with a link to that view."""
    response = client.post(
        "/importer",
        files={"fil": ("valid.xlsx", (TESTDATA / "valid.xlsx").read_bytes())},
        headers=ORIGIN,
        follow_redirects=False,
    )
    assert response.status_code == 303
    location = response.headers["location"]
    match = re.fullmatch(r"/importer/([0-9]+)\?lastet=1", location)
    assert match, location
    assert status(client.get(location).text) == ACCEPTED
    page = client.get("/importer").text
    assert status(page) is None
    assert pending_links(page) == {f"import-{match.group(1)}": f"/importer/{match.group(1)}"}
    rows = pending_rows(page)
    assert len(rows) == 1
    row_id, cells = rows[0]
    assert row_id == f"import-{match.group(1)}"
    assert cells[:3] == ["Leverandør Alfa", "EXP-20261120-0003", "valid.xlsx"]
    assert re.fullmatch(r"[0-9]{2}\.[0-9]{2}\.[0-9]{4} [0-9]{2}:[0-9]{2}", cells[3]), cells[3]
    assert NO_PENDING_IMPORTS not in html_module.unescape(page)


def test_fr11_reload_lists_exactly_one_pending_import_without_the_status(client, settings):
    """Acceptance: valid.xlsx uploaded, page reloaded: one pending import for Alfa."""
    upload(client, "valid.xlsx", (TESTDATA / "valid.xlsx").read_bytes())
    page = client.get("/importer").text
    assert status(page) is None
    assert [cells[:3] for _, cells in pending_rows(page)] == [
        ["Leverandør Alfa", "EXP-20261120-0003", "valid.xlsx"]
    ]


@pytest.mark.parametrize("value", ["999", "abc", "", "1 OR 1=1", "2"])
def test_status_only_with_the_uploaded_flag(client, settings, value):
    response = upload(client, "valid.xlsx", (TESTDATA / "valid.xlsx").read_bytes())
    view = response.url.path
    response = client.get(view, params={"lastet": value})
    assert response.status_code == 200
    assert status(response.text) is None
    assert status(client.get("/importer", params={"lastet": value}).text) is None


def test_f5_older_export_on_the_screen(client, settings):
    """OLDER."""
    response = upload(client, "older-export.xlsx", (TESTDATA / "older-export.xlsx").read_bytes())
    assert_rejected(response, settings, [OLDER])
    assert pending_rows(response.text) == []


def test_f5_reused_export_with_an_approved_import_on_the_screen(
    app, client, settings, approved_import
):
    """REUSED: the approved import is set up in test data."""
    approved_import(app.state.sessions, BETA_EXPORT.export_id)
    data = (TESTDATA / "reused-export.xlsx").read_bytes()
    response = upload(client, "reused-export.xlsx", data)
    assert_rejected(response, settings, [ALREADY_APPROVED])
    assert pending_rows(response.text) == []


def test_fr11_second_upload_is_refused_with_a_link_to_the_pending_import(client, settings):
    """SECOND: the alert links to the pending import's change view."""
    data = (TESTDATA / "valid.xlsx").read_bytes()
    upload(client, "valid.xlsx", data)
    files_before = stored(settings)
    response = upload(client, "valid.xlsx", data)
    assert response.status_code == 200
    assert 'role="status"' not in response.text
    text = alert(response.text)
    assert REFUSED in html_module.unescape(text)
    assert NOTHING_STORED in text
    link = re.search(r'<a href="/importer/([0-9]+)">([^<]*)</a>', text)
    assert link and link.group(2) == "Se importen som venter"
    rows = pending_rows(response.text)
    assert [row_id for row_id, _ in rows] == [f"import-{link.group(1)}"]  # the pending one
    view = client.get(f"/importer/{link.group(1)}")
    assert view.status_code == 200 and "<h1>Endringsvisning</h1>" in view.text
    assert stored(settings) == files_before


def test_fr12_file_rule_is_shown_before_the_pending_refusal(client, settings):
    """ORDER."""
    upload(client, "valid.xlsx", (TESTDATA / "valid.xlsx").read_bytes())
    response = upload(client, "older-export.xlsx", (TESTDATA / "older-export.xlsx").read_bytes())
    assert messages(response.text) == [OLDER]
    assert REFUSED not in html_module.unescape(response.text)


def test_failed_commit_says_nothing_is_stored(app, client, settings):
    """SAVE_FAILS: the commit fails after the file is written."""
    from sqlalchemy import event

    def fail_commit(session):
        raise OSError("disk I/O error")

    event.listen(app.state.sessions, "before_commit", fail_commit)
    try:
        response = upload(client, "valid.xlsx", (TESTDATA / "valid.xlsx").read_bytes())
    finally:
        event.remove(app.state.sessions, "before_commit", fail_commit)
    assert response.status_code == 500
    assert "kunne ikke lagres. Ingenting er lagret." in alert(response.text)
    assert stored(settings) == []
    assert pending_rows(response.text) == []


def test_button_script_and_progress_region(client):
    """BUTTON: the script is a static file (CSP); without it the form still posts."""
    html = client.get("/importer").text
    script = re.search(
        r'<script src="(/static/importer\.js\?v=[0-9a-f]{12})" defer></script>', html
    )
    assert script, "no importer script"
    assert "<script>" not in html  # no inline script: the CSP would block it
    assert re.search(
        r'<button class="button button-primary" id="upload-button" type="submit" '
        r'aria-describedby="upload-hint">',
        html,
    )
    hint = re.search(r'<span class="hint" id="upload-hint">([^<]*)</span>', html)
    assert hint and html_module.unescape(hint.group(1)) == "Velg en .xlsx-fil først."
    assert "disabled" not in html  # disabled only by the script, so the form works without it
    region = re.search(
        r'<div class="upload-progress" id="upload-progress" aria-live="polite" '
        r'data-message="([^"]*)"></div>',
        html,
    )
    assert region and html_module.unescape(region.group(1)) == "Leser fila …"
    response = client.get(script.group(1))
    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    js = response.text
    for needed in (
        "upload-button",
        "field-file",
        "upload-progress",
        "disabled",
        "progress",
        "pageshow",
    ):
        assert needed in js, needed


def test_f1_not_xlsx_name(client, settings):
    response = upload(client, "valid.xls", (TESTDATA / "valid.xlsx").read_bytes())
    assert_rejected(response, settings, ["F1: " + FILE_PROBLEMS[NOT_XLSX]])


def test_f1_unreadable(client, settings):
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("readme.txt", "no workbook")
    response = upload(client, "x.xlsx", stream.getvalue())
    assert_rejected(response, settings, ["F1: " + FILE_PROBLEMS[UNREADABLE]])


def test_f1_too_big(client, settings):
    response = upload(client, "x.xlsx", b"\0" * (MAX_FILE_BYTES + 10))
    assert_rejected(response, settings, ["F1: Fila er større enn 5 MB."])


def test_f1_zip_bomb(client, settings):
    stream = BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        archive.writestr("xl/worksheets/sheet1.xml", b"\0" * (MAX_UNCOMPRESSED_BYTES + 1))
    response = upload(client, "x.xlsx", stream.getvalue())
    assert_rejected(response, settings, ["F1: Fila er større enn 50 MB når den pakkes ut."])


def test_f1_macro(client, settings, xlsx_files):
    data = xlsx_files.with_members(xlsx_files.example("valid.xlsx"), {"xl/vbaProject.bin": b"x"})
    response = upload(client, "valid.xlsx", data)
    assert_rejected(response, settings, ["F1: " + FILE_PROBLEMS[MACRO]])


def test_f1_too_many_rows(client, settings, xlsx_files):
    rows = [xlsx_files.job_row(f"PTS-{n:04d}") for n in range(1, MAX_JOB_ROWS + 2)]
    response = upload(client, "x.xlsx", xlsx_files.workbook(rows))
    assert_rejected(response, settings, ["F1: Fila har mer enn 500 jobbrader."])


def test_f2_and_f3_wrong_template(client, settings, xlsx_files):
    response = upload(client, "x.xlsx", xlsx_files.example("wrong-template.xlsx"))
    expected = ["F2: Kolonnen «Sveiset» mangler.", "F3: " + FILE_PROBLEMS[MISSING_EXPORT_ID]]
    assert_rejected(response, settings, expected)


def test_f2_no_sheet(client, settings, xlsx_files):
    response = upload(client, "x.xlsx", xlsx_files.workbook([xlsx_files.job_row()], sheet="Ark1"))
    assert_rejected(response, settings, ["F2: Arket «Jobber» mangler."])


def test_f4_empty(client, settings, xlsx_files):
    response = upload(client, "x.xlsx", xlsx_files.example("empty.xlsx"))
    assert_rejected(response, settings, ["F4: " + FILE_PROBLEMS[NO_JOB_ROWS]])


def test_f3_differing(client, settings, xlsx_files):
    rows = [
        xlsx_files.job_row("PTS-0001"),
        xlsx_files.job_row("PTS-0002", export_id="EXP-20261106-0001"),
    ]
    response = upload(client, "x.xlsx", xlsx_files.workbook(rows))
    assert_rejected(
        response,
        settings,
        ["F3: Fila har flere eksport-ID-er: «EXP-20261120-0003» og «EXP-20261106-0001»."],
    )


def test_f3_unknown(client, settings, xlsx_files):
    rows = [xlsx_files.job_row("PTS-0001", export_id="EXP-20261127-0099")]
    response = upload(client, "x.xlsx", xlsx_files.workbook(rows))
    assert_rejected(
        response, settings, ["F3: Eksport-ID «EXP-20261127-0099» er ikke laget av PTS."]
    )


def test_rejection_names_the_file_escaped(client, settings):
    response = upload(client, "<b>.csv", b"x")
    assert "Fila «&lt;b&gt;.csv» ble avvist:" in alert(response.text)


def test_folder_in_the_uploaded_name_is_dropped(client, settings):
    response = upload(client, "C:\\fakepath\\valid.xlsx", (TESTDATA / "valid.xlsx").read_bytes())
    assert "Fila «valid.xlsx» er lastet opp" in html_module.unescape(response.text)


@pytest.mark.parametrize("files", [{"fil": ("", b"")}, None])
def test_no_file_asks_for_one(client, settings, files):
    if files is None:  # a multipart form without the file field
        response = client.post("/importer", files={"annet": ("", b"")}, headers=ORIGIN)
    else:
        response = client.post("/importer", files=files, headers=ORIGIN)
    assert response.status_code == 200
    assert alert(response.text).strip() == "<p>Velg en fil å laste opp.</p>"
    assert not re.search(r"\bF[1-5]\b", alert(response.text))
    assert stored(settings) == []


def test_upload_post_needs_own_origin(client, settings):
    response = client.post("/importer", files={"fil": ("valid.xlsx", b"x")})
    assert response.status_code == 403
    assert stored(settings) == []


def test_failed_save_says_nothing_is_stored(client, settings, monkeypatch):
    import pts.services.imports as imports_module

    def failing_replace(source, target):
        raise OSError("disk full")

    monkeypatch.setattr(imports_module.os, "replace", failing_replace)
    response = upload(client, "valid.xlsx", (TESTDATA / "valid.xlsx").read_bytes())
    assert response.status_code == 500
    assert "kunne ikke lagres. Ingenting er lagret." in alert(response.text)
    assert stored(settings) == []


def test_f1_xlsx_name_with_bytes_that_are_not_a_zip(client, settings):
    response = upload(client, "valid.xlsx", (TESTDATA / "not-xlsx.csv").read_bytes())
    assert_rejected(response, settings, ["F1: Fila er ikke en Excel-fil (.xlsx)."])


def test_f1_body_over_the_cap_is_refused_before_the_form_is_parsed(client, settings):
    response = upload(client, "valid.xlsx", b"\0" * (MAX_FILE_BYTES + 200 * 1024))
    assert int(response.request.headers["content-length"]) > MAX_FILE_BYTES + 64 * 1024
    assert_rejected(response, settings, ["F1: Fila er større enn 5 MB."])
    assert "<p>Fila ble avvist:</p>" in alert(response.text)  # no name: the form was not read


def test_failed_commit_and_failed_list_show_the_plain_error_page(
    app, client, settings, monkeypatch
):
    """After UPLOAD_FAILED the Importer list cannot be read either: the error page says it."""
    from sqlalchemy import event

    import pts.web.app as app_module

    def fail_commit(session):
        raise OSError("disk I/O error")

    def fail_list(session):
        raise OSError("database is unreadable")

    monkeypatch.setattr(app_module, "list_pending_imports", fail_list)
    event.listen(app.state.sessions, "before_commit", fail_commit)
    try:
        response = upload(client, "valid.xlsx", (TESTDATA / "valid.xlsx").read_bytes())
    finally:
        event.remove(app.state.sessions, "before_commit", fail_commit)
    assert response.status_code == 500
    text = html_module.unescape(response.text)
    assert "«valid.xlsx» kunne ikke lagres. Ingenting er lagret." in text
    assert 'id="upload-form"' not in response.text  # the plain error page, not Importer
    assert stored(settings) == []

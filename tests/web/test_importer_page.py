"""FR-11, FR-12, AD-8, AD-10, AD-11: the Importer screen, one test per file check."""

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
from pts.services.seed import reset_database
from pts.web.app import create_app
from pts.web.texts import FILE_PROBLEMS

BASE = "http://127.0.0.1:8000"
ORIGIN = {"origin": BASE}
TESTDATA = Path(__file__).resolve().parents[2] / "testdata"
NOTHING_STORED = "Ingenting er lagret."
ACCEPTED = (
    "Fila «valid.xlsx» besto filkontrollene: 6 jobbrader fra eksport EXP-20261120-0003 "
    "(Leverandør Alfa)."
)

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


def upload(client, name: str, data: bytes):
    return client.post("/importer", files={"fil": (name, data)}, headers=ORIGIN)


def alert(html: str) -> str:
    match = re.search(r'<div class="alert" role="alert">(.*?)</div>', html, re.S)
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


def test_fr11_importer_has_an_xlsx_upload_field(client):
    response = client.get("/importer")
    assert response.status_code == 200
    html = response.text
    assert "<h1>Importer</h1>" in html
    assert 'enctype="multipart/form-data"' in html
    assert '<input id="field-file" name="fil" type="file" accept=".xlsx">' in html
    assert 'role="alert"' not in html
    assert "ikke bygget" not in html


@pytest.mark.parametrize("name", sorted(DOCUMENTED))
def test_fr27a_each_example_file_shows_the_result_in_the_readme(client, settings, name):
    readme = (TESTDATA / "README.md").read_text(encoding="utf-8")
    response = upload(client, name, (TESTDATA / name).read_bytes())
    assert response.status_code == 200
    for message in DOCUMENTED[name]:
        assert f"«{message}»" in readme, message
        assert message in html_module.unescape(response.text), message
    if name == "valid.xlsx":
        assert '<p class="status" role="status">' in response.text
        assert 'role="alert"' not in response.text
        assert len(stored(settings)) == 1
        assert stored(settings)[0].name != name
    else:
        assert messages(response.text) == DOCUMENTED[name][:-1]
        assert stored(settings) == []


def test_accepted_upload_status(client, settings):
    response = upload(client, "valid.xlsx", (TESTDATA / "valid.xlsx").read_bytes())
    match = re.search(r'<p class="status" role="status">([^<]*)</p>', response.text)
    assert html_module.unescape(match.group(1)) == ACCEPTED
    assert [path.read_bytes() for path in stored(settings)] == [
        (TESTDATA / "valid.xlsx").read_bytes()
    ]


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
    assert "Fila «valid.xlsx» besto" in html_module.unescape(response.text)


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

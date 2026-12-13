"""FR-5 job detail page: fields, stage steps, active stage, history and the 404 page."""

import re
from datetime import date, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from pts.db.tables import HistoryEntry, Job
from pts.web.app import create_app

BASE = "http://127.0.0.1:8000"
VALID = {
    "room": "Rom 101",
    "area": "",
    "drawing_number": "DEMO-1001",
    "revision": "A",
    "supplier": "1",
    "due_date": "09.12.2026",
}


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    client = TestClient(app, base_url=BASE)
    client.post("/jobber/ny", data=VALID, headers={"origin": BASE})
    return client


def change_job(app, **values):
    with app.state.sessions.begin() as session:
        job = session.get(Job, "PTS-0001")
        for key, value in values.items():
            setattr(job, key, value)


def detail(client) -> str:
    response = client.get("/jobber/PTS-0001")
    assert response.status_code == 200
    return response.text


def shown(html: str, label: str) -> str:
    match = re.search(rf"<dt>{re.escape(label)}</dt><dd>([^<]*)</dd>", html)
    assert match, f"no field {label}"
    return match.group(1)


def steps(html: str) -> list[str]:
    """Each stage step as plain text, in order."""
    items = re.findall(r'<li class="step[^"]*"[^>]*>(.*?)</li>', html, re.S)
    return [" ".join(re.sub(r"<[^>]+>", " ", item).split()) for item in items]


def test_fr5_new_job_detail(client):
    html = detail(client)
    assert html.count("<h1>") == 1
    assert "<h1>PTS-0001 · DEMO-1001 · Rev. A</h1>" in html
    assert steps(html) == [
        "Material – Aktivt trinn",
        "Sveiset –",
        "Kontrollert –",
        "Sandblåst –",
        "Malt –",
        "Sluttkontroll –",
    ]
    assert '<ol class="steps">' in html
    assert html.count('aria-current="step"') == 1
    assert shown(html, "Aktivt trinn") == "Material"
    assert shown(html, "Rom") == "Rom 101"
    assert shown(html, "Område") == "–"
    assert shown(html, "Leverandør") == "Leverandør Alfa"
    assert shown(html, "Frist") == "09.12.2026"
    assert shown(html, "Vekt (kg)") == "–"
    assert shown(html, "Stoppet") == "Nei"
    assert shown(html, "Årsak til stopp") == "–"
    assert shown(html, "Forventet dato levert") == "–"
    assert shown(html, "Kommentar / avviksbeskrivelse") == "–"
    assert shown(html, "Sist sendt") == "–"
    assert "Ingen historikk ennå." in html
    assert "<table" not in html
    assert 'href="/jobber" aria-current="true">Jobber<' in html
    assert 'role="status"' not in html


def test_fr23_active_stage_follows_the_first_stage_without_a_date(app, client):
    change_job(app, material=date(2026, 11, 18), welded=date(2026, 11, 20))
    html = detail(client)
    assert shown(html, "Aktivt trinn") == "Kontrollert"
    assert steps(html)[:3] == [
        "Material 18.11.2026",
        "Sveiset 20.11.2026",
        "Kontrollert – Aktivt trinn",
    ]


def test_fr23_all_stages_dated_is_preparation_and_shipping(app, client):
    day = date(2026, 11, 20)
    change_job(
        app,
        material=day,
        welded=day,
        inspected=day,
        blasted=day,
        painted=day,
        final_inspection=day,
    )
    html = detail(client)
    assert shown(html, "Aktivt trinn") == "Klargjøring og forsendelse"
    assert 'aria-current="step"' not in html
    assert "Aktivt trinn</span>" not in html


def test_fr23_gap_shows_material_as_active(app, client):
    change_job(app, welded=date(2026, 11, 20))
    html = detail(client)
    assert shown(html, "Aktivt trinn") == "Material"
    assert steps(html)[:2] == ["Material – Aktivt trinn", "Sveiset 20.11.2026"]


def test_fr5_values_are_shown_in_norwegian_formats(app, client):
    change_job(
        app,
        weight=Decimal("42.5"),
        stopped=True,
        stop_reason="missing_material",
        expected_delivery_date=date(2026, 12, 7),
        comment="Venter på <plater>",
        area="Område A",
    )
    html = detail(client)
    assert shown(html, "Vekt (kg)") == "42,5"
    assert shown(html, "Stoppet") == "Ja"
    assert shown(html, "Årsak til stopp") == "Mangler materiale"
    assert shown(html, "Forventet dato levert") == "07.12.2026"
    assert shown(html, "Kommentar / avviksbeskrivelse") == "Venter på &lt;plater&gt;"
    assert shown(html, "Område") == "Område A"


def test_fr5_history_newest_first_with_all_columns(app, client):
    with app.state.sessions.begin() as session:
        for seq, time, field, old, new, source in [
            (1, datetime(2026, 11, 20, 8, 5), "material", None, "2026-11-18", "import"),
            (2, datetime(2026, 11, 22, 14, 30), "weight", "40", "42.5", "manual_update"),
            (3, datetime(2026, 11, 21, 9, 0), "stop_reason", None, "missing_material", "import"),
        ]:
            session.add(
                HistoryEntry(
                    seq=seq,
                    job_id="PTS-0001",
                    source=source,
                    import_id=None,
                    user="Planlegger (demo)",
                    time=time,
                    field=field,
                    old_value=old,
                    new_value=new,
                )
            )
    html = detail(client)
    assert "Ingen historikk ennå." not in html
    for header in ("Tidspunkt", "Bruker", "Kilde", "Felt", "Fra", "Til"):
        assert f'<th scope="col">{header}</th>' in html
    body = html.split("<tbody>")[1].split("</tbody>")[0]
    rows = [
        re.findall(r"<td[^>]*>([^<]*)</td>", row)
        for row in re.findall(r"<tr>(.*?)</tr>", body, re.S)
    ]
    assert rows == [
        [
            "21.11.2026 09:00",
            "Planlegger (demo)",
            "Import",
            "Årsak til stopp",
            "–",
            "Mangler materiale",
        ],
        [
            "22.11.2026 14:30",
            "Planlegger (demo)",
            "Manuell oppdatering",
            "Vekt (kg)",
            "40",
            "42,5",
        ],
        ["20.11.2026 08:05", "Planlegger (demo)", "Import", "Material", "–", "18.11.2026"],
    ]


@pytest.mark.parametrize("path", ["/jobber/PTS-9999", "/jobber/xyz"])
def test_fr5_unknown_job_shows_the_norwegian_404_page(client, path):
    response = client.get(path)
    assert response.status_code == 404
    assert "Siden finnes ikke" in response.text


def test_fr5_creation_message_needs_the_exact_flag(client):
    assert 'role="status"' not in client.get("/jobber/PTS-0001?opprettet=ja").text
    html = client.get("/jobber/PTS-0001?opprettet=1").text
    assert (
        '<p class="status" role="status" tabindex="-1" autofocus>Jobb PTS-0001 er opprettet</p>'
        in html
    )


def test_new_job_form_is_still_served_at_jobber_ny(client):
    response = client.get("/jobber/ny")
    assert response.status_code == 200
    assert "Lagre jobb" in response.text

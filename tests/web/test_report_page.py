"""Story 10.1: the printable progress report (FR-35)."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pts.services.seed import reset_database
from pts.web.app import NO_AREA_VALUE, create_app

ORIGIN = "http://127.0.0.1"
CSS = (Path(__file__).resolve().parents[2] / "src/pts/web/static/pts.css").read_text("utf-8")


@pytest.fixture
def client(settings):
    reset_database(settings)
    app = create_app(settings)
    with TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN}) as client:
        yield client
    app.state.sessions.kw["bind"].dispose()


def table(html: str, title: str) -> dict[str, list[str]]:
    part = html[html.index(f">{title}</h2>") :]
    part = part[: part.index("</table>")]
    return {
        name: re.findall(r"<td>([^<]*)</td>", cells)
        for name, cells in re.findall(r'<th scope="row">([^<]+)</th>(.*?)</tr>', part)
    }


def test_fr35_date_figures_and_a_table_per_area_and_room(client):
    html = client.get("/rapport").text
    assert "Rapportdato: 27.11.2026" in html and "Utvalg: alle jobber" in html
    figures = table(html, "Hovedtall")
    assert figures["Sveiset"] == ["8 av 17", "47 %"]
    assert figures["Levert"] == ["2 av 17", "12 %"]
    assert list(figures) == ["Sveiset", "Overflatebehandlet", "Levert"]
    stages = table(html, "Fremdrift per stadium")
    assert stages["Material"] == ["12 av 17", "71 %"] and len(stages) == 6
    rooms = table(html, "Per rom")
    assert [row[-1] for row in rooms.values()] == ["17 %", "44 %", "44 %", "39 %", "42 %", "50 %"]
    areas = table(html, "Per område")
    assert list(areas)[-1] == "Uten område"
    # Job count, the six stages and delivered add up over the areas and over the rooms.
    for rows in (areas, rooms):
        totals = [sum(int(row[i]) for row in rows.values()) for i in range(8)]
        assert totals == [17, 12, 8, 6, 5, 4, 3, 2]


def test_fr35_limited_to_one_area_or_room(client):
    html = client.get("/rapport", params={"omrade": "Område A"}).text
    assert "Utvalg: Område: Område A" in html and list(table(html, "Per område")) == ["Område A"]
    assert list(table(html, "Per rom")) == ["0101", "0102"]
    html = client.get("/rapport", params={"rom": "0310"}).text
    assert list(table(html, "Per rom")) == ["0310"]
    html = client.get("/rapport", params={"omrade": NO_AREA_VALUE}).text
    assert list(table(html, "Per område")) == ["Uten område"]
    assert "Ingen jobber i utvalget." in client.get("/rapport", params={"rom": "9999"}).text


def test_fr35_printing_leaves_out_navigation_and_buttons(client):
    printed = CSS[CSS.index("@media print {") :]
    assert ".side-nav, .skip-link, .no-print, .button { display: none !important; }" in printed
    html = client.get("/rapport").text
    assert re.search(r'<form class="[^"]*no-print"', html)
    assert "@media screen {\n:root[data-theme" in CSS  # printed in the light colours

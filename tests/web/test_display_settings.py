"""Story 10.2: theme and text size (FR-32)."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pts.services.seed import reset_database
from pts.web.app import create_app

ORIGIN = "http://127.0.0.1"
CSS = (Path(__file__).resolve().parents[2] / "src/pts/web/static/pts.css").read_text("utf-8")


@pytest.fixture
def client(settings):
    reset_database(settings)
    app = create_app(settings)
    with TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN}) as client:
        yield client
    app.state.sessions.kw["bind"].dispose()


def test_fr32_light_and_normal_are_the_defaults(client):
    assert 'data-theme="light" data-size="normal"' in client.get("/oversikt").text
    html = client.get("/visningsvalg").text
    assert 'value="light" checked' in html and 'value="normal" checked' in html


def test_fr32_the_choice_stays_and_changes_no_data(client, settings):
    before = settings.database_path.read_bytes()
    response = client.post(
        "/visningsvalg", data={"tema": "dark", "storrelse": "large"}, follow_redirects=False
    )
    cookies = response.headers.get_list("set-cookie")
    assert len(cookies) == 2 and all("Max-Age=" in cookie for cookie in cookies)  # survives
    for url in ("/oversikt", "/jobber", "/jobber/PTS-0001", "/finnes-ikke"):
        assert 'data-theme="dark" data-size="large"' in client.get(url).text
    assert settings.database_path.read_bytes() == before


def test_fr32_an_unknown_cookie_or_value_is_the_default(client):
    client.cookies.set("pts_theme", '"><script>')
    assert 'data-theme="light"' in client.get("/jobber").text
    client.post("/visningsvalg", data={"tema": "pink"})
    assert 'data-theme="light" data-size="normal"' in client.get("/jobber").text


def colours(selector: str) -> dict[str, str]:
    block = CSS[CSS.index(selector + " {") :]
    block = block[: block.index("}")]
    return dict(re.findall(r"--([a-z-]+): (#[0-9A-Fa-f]{6});", block))


def contrast(first: str, second: str) -> float:
    def luminance(colour: str) -> float:
        channels = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


TEXT_PAIRS = (
    "text:background text:surface text:surface-muted text:ready-surface text-muted:background "
    "text-muted:surface link:background link:surface on-primary:primary danger:danger-surface "
    "danger:surface warning:warning-surface ready:ready-surface link:ready-surface "
    "nav-text:nav accent:nav-active link:danger-surface link:surface-muted link-visited:surface "
    "link-visited:background link-visited:surface-muted link-visited:danger-surface "
    "link-visited:ready-surface text-muted:surface-muted text-muted:ready-surface"
).split()
SHAPE_PAIRS = (
    "border-input:surface focus-on-light:surface focus-on-light:background progress:surface "
    "progress:bar-track border-input:background focus-on-light:ready-surface "
    "ring-welded:hero ring-surface:hero ring-delivered:hero"
).split()


@pytest.mark.parametrize("selector", [":root", ':root[data-theme="dark"]'])
def test_fr32_both_themes_pass_the_contrast_check(selector):
    palette = colours(":root") | colours(selector)
    low = {
        pair: round(contrast(*(palette[name] for name in pair.split(":"))), 2)
        for pairs, minimum in ((TEXT_PAIRS, 4.5), (SHAPE_PAIRS, 3))
        for pair in pairs
        if contrast(*(palette[name] for name in pair.split(":"))) < minimum
    }
    assert not low

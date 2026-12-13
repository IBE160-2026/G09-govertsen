"""Story 1.1: local web shell, request protection and defaults (NFR-3, AD-9, AD-12)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pts.settings import Settings, load_settings
from pts.web.app import PAGES, create_app

BASE = "http://127.0.0.1:8000"
REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def client(settings):
    return TestClient(create_app(settings), base_url=BASE)


@pytest.mark.parametrize(("path", "label"), PAGES)
def test_page_has_navigation_skip_link_and_current_page(client, path, label):
    response = client.get(path)
    assert response.status_code == 200
    html = response.text
    assert html.index("Hopp til innhold") < html.index('class="side-nav"')
    assert f'<a href="{path}" aria-current="page">{label}</a>' in html


def test_start_page_is_the_overview(client):
    assert client.get("/").url.path == "/oversikt"


def test_stylesheet_has_design_tokens(client):
    css = client.get("/static/pts.css").text
    assert "--nav: #10271F;" in css
    assert "--focus-on-dark" in css


@pytest.mark.parametrize("host", ["example.com", "127.0.0.1.example.com", "", "[::1"])
def test_foreign_host_is_refused(client, host):
    assert client.get("/jobber", headers={"host": host}).status_code == 400


def test_localhost_is_accepted(client):
    assert client.get("/jobber", headers={"host": "localhost:8000"}).status_code == 200


@pytest.mark.parametrize("headers", [{}, {"origin": "http://example.com"}, {"origin": "null"}])
def test_post_with_missing_or_foreign_origin_is_refused(client, headers):
    assert client.post("/jobber", headers=headers).status_code == 403


def test_post_with_own_origin_passes_the_check(client):
    # 405: the request reached routing; there is no POST route yet.
    response = client.post("/jobber", headers={"origin": BASE})
    assert response.status_code == 405
    assert response.headers["allow"] == "GET"
    assert "Forespørselen kunne ikke behandles" in response.text


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_api_docs_are_off(client, path):
    assert client.get(path).status_code == 404


def test_unknown_page_shows_the_norwegian_error_page(client):
    response = client.get("/finnes-ikke")
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("text/html")
    assert "Siden finnes ikke" in response.text
    assert 'class="side-nav"' in response.text


def test_unexpected_error_shows_a_plain_norwegian_page(caplog, settings):
    app = create_app(settings)

    @app.get("/crash")
    def crash():
        raise RuntimeError("secret detail")

    response = TestClient(app, base_url=BASE, raise_server_exceptions=False).get("/crash")
    assert response.status_code == 500
    assert "Ingenting ble endret" in response.text
    assert "secret detail" not in response.text
    errors = [r for r in caplog.records if r.name == "pts" and r.levelname == "ERROR"]
    assert len(errors) == 1
    assert isinstance(errors[0].exc_info[1], RuntimeError)


def test_safe_defaults_without_configuration(tmp_path):
    settings = load_settings(tmp_path / "missing.toml")
    assert settings.user_name == "Planlegger (demo)"
    assert settings.demo_today is None


def test_committed_example_configuration_matches_the_defaults():
    example = REPO_ROOT / "pts.example.toml"
    assert example.is_file()
    assert load_settings(example) == Settings()


def test_stylesheet_link_changes_with_the_stylesheet(client):
    # A browser must fetch a changed stylesheet instead of keeping an old copy.
    from pts.web.app import CSS_VERSION

    html = client.get("/jobber").text
    assert f'href="/static/pts.css?v={CSS_VERSION}"' in html
    assert client.get(f"/static/pts.css?v={CSS_VERSION}").status_code == 200

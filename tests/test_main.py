"""AD-12: `pts` listens on 127.0.0.1 only; AD-16: `pts-reset` recreates the seed; old schema."""

import sqlite3

import pytest

import pts.__main__ as entry
from pts.settings import Settings


def test_main_binds_to_localhost_on_the_configured_port(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(entry, "load_settings", lambda: Settings(data_dir=tmp_path, port=8123))
    monkeypatch.setattr(entry.uvicorn, "run", lambda app, **kwargs: calls.append(kwargs))
    entry.main()
    assert calls == [{"host": "127.0.0.1", "port": 8123}]


def test_reset_command_recreates_the_database(monkeypatch, settings, capsys):
    monkeypatch.setattr(entry, "load_settings", lambda: settings)
    settings.data_dir.mkdir()
    settings.database_path.write_text("not a database")
    entry.reset()
    assert settings.database_path.read_bytes().startswith(b"SQLite format 3")
    assert "Databasen er laget på nytt" in capsys.readouterr().out


def test_old_schema_stops_pts_with_the_reset_message(monkeypatch, settings, capsys):
    settings.data_dir.mkdir()
    with sqlite3.connect(settings.database_path) as connection:  # a job table from Story 1.2
        connection.execute("CREATE TABLE job (job_id VARCHAR PRIMARY KEY, room VARCHAR)")
    connection.close()
    before = settings.database_path.read_bytes()
    started = []
    monkeypatch.setattr(entry, "load_settings", lambda: settings)
    monkeypatch.setattr(entry.uvicorn, "run", lambda app, **kwargs: started.append(app))
    with pytest.raises(SystemExit) as stopped:
        entry.main()
    assert stopped.value.code == 1
    assert started == []
    message = capsys.readouterr().err
    assert "annen versjon av PTS" in message
    assert "uv run pts-reset" in message
    assert str(settings.database_path) in message
    assert settings.database_path.read_bytes() == before


def test_file_that_is_not_a_database_stops_pts_with_the_reset_message(
    monkeypatch, settings, capsys
):
    settings.data_dir.mkdir()
    settings.database_path.write_bytes(b"not a database, just text" * 100)
    before = settings.database_path.read_bytes()
    started = []
    monkeypatch.setattr(entry, "load_settings", lambda: settings)
    monkeypatch.setattr(entry.uvicorn, "run", lambda app, **kwargs: started.append(app))
    with pytest.raises(SystemExit) as stopped:
        entry.main()
    assert stopped.value.code == 1
    assert started == []
    message = capsys.readouterr().err
    assert "ikke en PTS-database" in message
    assert "uv run pts-reset" in message
    assert settings.database_path.read_bytes() == before


def test_failed_reset_says_so_in_norwegian_and_exits_1(monkeypatch, settings, capsys):
    def failing_reset(settings):
        raise RuntimeError("seed failed")

    monkeypatch.setattr(entry, "load_settings", lambda: settings)
    monkeypatch.setattr(entry, "reset_database", failing_reset)
    with pytest.raises(SystemExit) as stopped:
        entry.reset()
    assert stopped.value.code == 1
    captured = capsys.readouterr()
    assert "Databasen er laget på nytt" not in captured.out
    assert "Kunne ikke lage databasen" in captured.err
    assert "ingen brukbar database" in captured.err
    assert "uv run pts-reset" in captured.err
    assert "Traceback" not in captured.err

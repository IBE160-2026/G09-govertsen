"""AD-12: the `pts` command listens on 127.0.0.1 only; AD-16: `pts-reset` recreates the seed."""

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

"""AD-12: the `pts` command listens on 127.0.0.1 only, on the configured port."""

import pts.__main__ as entry
from pts.settings import Settings


def test_main_binds_to_localhost_on_the_configured_port(monkeypatch):
    calls = []
    monkeypatch.setattr(entry, "load_settings", lambda: Settings(port=8123))
    monkeypatch.setattr(entry.uvicorn, "run", lambda app, **kwargs: calls.append(kwargs))
    entry.main()
    assert calls == [{"host": "127.0.0.1", "port": 8123}]

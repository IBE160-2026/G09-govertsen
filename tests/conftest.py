"""Shared fixtures. No test may write to the repository's `data/` folder."""

import pytest

from pts.services.seed import DEMO_TODAY
from pts.settings import Settings


@pytest.fixture(autouse=True)
def _run_in_temporary_folder(tmp_path, monkeypatch):
    # A relative path such as the default `data/` then lands in the test's own folder.
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(data_dir=tmp_path / "data", demo_today=DEMO_TODAY)

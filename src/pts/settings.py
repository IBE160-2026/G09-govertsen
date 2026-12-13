"""The only place that reads configuration and the environment (AD-9)."""

import os
import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    user_name: str = "Planlegger (demo)"
    data_dir: Path = Path("data")
    port: int = 8000
    demo_today: date | None = None

    @property
    def database_path(self) -> Path:
        return self.data_dir / "pts.sqlite3"

    @property
    def upload_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def export_dir(self) -> Path:
        """Generated supplier files."""
        return self.data_dir / "exports"


def load_settings(path: Path | None = None) -> Settings:
    """Read `pts.toml` (or PTS_CONFIG) if it exists; otherwise use the safe defaults."""
    path = path or Path(os.environ.get("PTS_CONFIG", "pts.toml"))
    if not path.is_file():
        return Settings()
    values = tomllib.loads(path.read_text(encoding="utf-8"))
    if "data_dir" in values:
        values["data_dir"] = Path(values["data_dir"])
    return Settings(**values)

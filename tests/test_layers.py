"""AD-1: the domain imports no web, database or Excel library."""

import ast
from pathlib import Path

FORBIDDEN = {"fastapi", "starlette", "sqlalchemy", "openpyxl", "jinja2"}
FORBIDDEN_INTERNAL = ("pts.web", "pts.services", "pts.db", "pts.excel")


def imported_modules(path: Path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module


def test_domain_is_pure():
    domain = Path(__file__).resolve().parents[1] / "src" / "pts" / "domain"
    files = list(domain.rglob("*.py"))
    assert files, f"no domain files found in {domain}"
    for path in files:
        for module in imported_modules(path):
            assert module.split(".")[0] not in FORBIDDEN, f"{path}: {module}"
            assert not module.startswith(FORBIDDEN_INTERNAL), f"{path}: {module}"

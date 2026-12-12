"""AD-1: the domain imports no web, database or Excel library, and the layers point one way."""

import ast
from pathlib import Path

import pytest

FORBIDDEN = {"fastapi", "starlette", "sqlalchemy", "openpyxl", "jinja2"}
FORBIDDEN_INTERNAL = ("pts.web", "pts.services", "pts.db", "pts.excel")


def imported_modules(path: Path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module


PACKAGES = Path(__file__).resolve().parents[1] / "src" / "pts"


def package_files(name: str) -> list[Path]:
    files = list((PACKAGES / name).rglob("*.py"))
    assert files, f"no files found in {PACKAGES / name}"
    return files


def imports_any(module: str, names) -> bool:
    return any(module == name or module.startswith(name + ".") for name in names)


def test_domain_is_pure():
    for path in package_files("domain"):
        for module in imported_modules(path):
            assert module.split(".")[0] not in FORBIDDEN, f"{path}: {module}"
            assert not module.startswith(FORBIDDEN_INTERNAL), f"{path}: {module}"


def test_web_does_not_reach_the_database_or_excel():
    for path in package_files("web"):
        for module in imported_modules(path):
            assert not imports_any(module, ("sqlalchemy", "pts.db", "pts.excel")), (
                f"{path}: {module}"
            )


@pytest.mark.parametrize("package", ["db", "excel"])
def test_adapters_do_not_import_services_or_web(package):
    for path in package_files(package):
        for module in imported_modules(path):
            assert not imports_any(module, ("pts.services", "pts.web")), f"{path}: {module}"

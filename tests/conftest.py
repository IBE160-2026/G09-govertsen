"""Shared fixtures. No test may write to the repository's `data/` folder."""

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from openpyxl import Workbook, load_workbook

from pts.db.tables import APPROVED, Export, PendingImport
from pts.domain.fields import FILE_FIELDS
from pts.services.seed import ALFA_LATEST_EXPORT, DEMO_TODAY
from pts.settings import Settings

TESTDATA = Path(__file__).resolve().parents[1] / "testdata"


@pytest.fixture(autouse=True)
def _run_in_temporary_folder(tmp_path, monkeypatch):
    # A relative path such as the default `data/` then lands in the test's own folder.
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(data_dir=tmp_path / "data", demo_today=DEMO_TODAY)


class XlsxFiles:
    """Builds supplier files for the upload tests, in memory."""

    headers = [spec.label for spec in FILE_FIELDS]
    export_id = ALFA_LATEST_EXPORT.export_id

    @staticmethod
    def example(name: str) -> bytes:
        return (TESTDATA / name).read_bytes()

    def job_row(self, job_id: str = "PTS-0001", **values: object) -> list[object]:
        """One row in file column order; `export_id` defaults to Alfa's latest export."""
        values = {"export_id": self.export_id, "job_id": job_id, **values}
        return [values.get(spec.key) for spec in FILE_FIELDS]

    def workbook(
        self,
        rows: Sequence[Sequence[object]],
        headers: Sequence[object] | None = None,
        sheet: str = "Jobber",
    ) -> bytes:
        """A plain workbook: one sheet with a header row and `rows` (formulas allowed)."""
        workbook = Workbook()
        jobs = workbook.active
        jobs.title = sheet
        jobs.append(list(self.headers if headers is None else headers))
        for row in rows:
            jobs.append(list(row))
        return self.saved(workbook)

    @staticmethod
    def saved(workbook: Workbook) -> bytes:
        stream = BytesIO()
        workbook.save(stream)
        return stream.getvalue()

    def edit(self, data: bytes, change: Callable[[object], None]) -> bytes:
        """`data` with `change` applied to its sheet «Jobber»."""
        workbook = load_workbook(BytesIO(data))
        change(workbook["Jobber"])
        return self.saved(workbook)

    @staticmethod
    def with_members(data: bytes, members: Mapping[str, bytes]) -> bytes:
        """`data` with zip members added or replaced."""
        stream = BytesIO()
        with ZipFile(BytesIO(data)) as source, ZipFile(stream, "w", ZIP_DEFLATED) as copy:
            for member in source.infolist():
                if member.filename not in members:
                    copy.writestr(member, source.read(member))
            for name, content in members.items():
                copy.writestr(name, content)
        return stream.getvalue()


@pytest.fixture
def xlsx_files() -> XlsxFiles:
    return XlsxFiles()


def add_approved_import(sessions, export_id: str) -> int:
    """Test data only: an approved import from `export_id`, written straight to the table.

    Approval does not exist before Epic 4 and the seed has no approved import (AD-16), so
    the tests for F5 «already approved» set one up here. No file is stored for it.
    """
    with sessions() as session, session.begin():
        export = session.get(Export, export_id)
        assert export is not None, export_id
        approved = PendingImport(
            export_id=export_id,
            supplier_id=export.supplier_id,
            state=APPROVED,
            file_name="godkjent-i-testdata.xlsx",
            stored_name=f"approved-in-test-data-{export_id}.xlsx",
            uploaded_at=datetime(2026, 11, 20, 13, 0),
            user="Test",
        )
        session.add(approved)
        session.flush()
        return approved.id


@pytest.fixture
def approved_import() -> Callable[[object, str], int]:
    """`approved_import(sessions, export_id)` sets up an approved import in test data."""
    return add_approved_import

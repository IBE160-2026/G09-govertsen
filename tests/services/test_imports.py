"""FR-11, FR-12, AD-2, AD-3, AD-10: receiving an upload on a seeded temporary SQLite file."""

import re
import threading
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.exc import IntegrityError

import pts.services.imports as imports_module
from pts.clock import Clock
from pts.db.tables import PENDING, Base, ImportCell, Job, PendingImport, Supplier
from pts.domain.cells import raw_from_text
from pts.domain.comparison import Case, Match, Write
from pts.domain.fields import FILE_FIELDS
from pts.domain.file_checks import (
    EXPORT_ALREADY_APPROVED,
    F1,
    F2,
    F3,
    F4,
    F5,
    MISSING_COLUMN,
    MISSING_EXPORT_ID,
    NO_JOB_ROWS,
    NOT_XLSX,
    OLDER_EXPORT,
    UNKNOWN_EXPORT_ID,
)
from pts.excel.reader import read_supplier_file
from pts.services.errors import (
    SUPPLIER_HAS_PENDING_IMPORT,
    AppError,
    FileRejected,
    SupplierHasPendingImport,
)
from pts.services.exports import generate_supplier_file
from pts.services.imports import (
    UNKNOWN_IMPORT,
    UPLOAD_FAILED,
    evaluate_pending_import,
    get_change_view,
    get_import_rows,
    list_pending_imports,
    receive_upload,
)
from pts.services.seed import (
    ALFA,
    ALFA_FIRST_EXPORT,
    ALFA_LATEST_EXPORT,
    BETA,
    BETA_EXPORT,
    DEMO_TODAY,
    init_database,
    reset_database,
)

NOW = datetime(2026, 11, 27, 9, 30)
CLOCK = Clock(DEMO_TODAY, NOW)
USER = "Planlegger (test)"
UNKNOWN_ID = "EXP-20261127-0099"
# What an upload may write; every other table must be unchanged by it (FR-17).
IMPORT_TABLES = {PendingImport.__tablename__, ImportCell.__tablename__}


@pytest.fixture
def sessions(settings):
    reset_database(settings)
    sessions = init_database(settings)
    yield sessions
    sessions.kw["bind"].dispose()


def receive(sessions, settings, name, data, clock=CLOCK):
    with sessions() as session:
        return receive_upload(session, settings, clock, name, data, USER)


def imports(sessions) -> list[tuple]:
    """Every stored import: (id, supplier_id, export_id, state, file_name, stored_name)."""
    with sessions() as session:
        return [
            tuple(row)
            for row in session.execute(
                select(
                    PendingImport.id,
                    PendingImport.supplier_id,
                    PendingImport.export_id,
                    PendingImport.state,
                    PendingImport.file_name,
                    PendingImport.stored_name,
                ).order_by(PendingImport.id)
            )
        ]


def cell_count(sessions) -> int:
    with sessions() as session:
        return session.scalar(select(func.count()).select_from(ImportCell))


def stored_files(settings) -> list:
    folder = settings.upload_dir
    return sorted(folder.iterdir()) if folder.exists() else []


def snapshot(sessions) -> dict:
    """Every row of every table but the import tables, as plain tuples."""
    with sessions() as session:
        return {
            table.name: sorted(tuple(row) for row in session.execute(select(table)))
            for table in Base.metadata.sorted_tables
            if table.name not in IMPORT_TABLES
        }


def with_export_id(xlsx_files, export_id):
    def change(sheet):
        for row in range(2, sheet.max_row + 1):
            sheet.cell(row=row, column=1).value = export_id

    return xlsx_files.edit(xlsx_files.example("valid.xlsx"), change)


def test_fr12_accepted_file_is_stored_under_a_generated_name(sessions, settings, xlsx_files):
    data = xlsx_files.example("valid.xlsx")
    accepted = receive(sessions, settings, "valid.xlsx", data)
    assert accepted.export_id == ALFA_LATEST_EXPORT.export_id
    assert accepted.supplier_name == "Leverandør Alfa"
    assert accepted.row_count == 6
    assert accepted.file_name == "valid.xlsx"
    files = stored_files(settings)
    assert [path.name for path in files] == [accepted.stored_name]
    assert accepted.stored_name != "valid.xlsx"
    assert re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{32}\.xlsx", accepted.stored_name)
    assert files[0].read_bytes() == data


def test_fr12_two_accepted_uploads_get_two_names(sessions, settings, xlsx_files):
    first = receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    second = receive(
        sessions, settings, "reused-export.xlsx", xlsx_files.example("reused-export.xlsx")
    )
    assert first.stored_name != second.stored_name
    assert len(stored_files(settings)) == 2


def test_f3_unknown_export_id_is_named(sessions, settings, xlsx_files):
    with pytest.raises(FileRejected) as rejected:
        receive(sessions, settings, "x.xlsx", with_export_id(xlsx_files, UNKNOWN_ID))
    assert [(p.rule, p.code, p.values) for p in rejected.value.problems] == [
        (F3, UNKNOWN_EXPORT_ID, {"export_id": UNKNOWN_ID})
    ]
    assert stored_files(settings) == []


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("not-xlsx.csv", [(F1, NOT_XLSX)]),
        ("wrong-template.xlsx", [(F2, MISSING_COLUMN), (F3, MISSING_EXPORT_ID)]),
        ("empty.xlsx", [(F4, NO_JOB_ROWS)]),
    ],
)
def test_fr12_rejected_example_raises_every_problem_and_stores_nothing(
    sessions, settings, xlsx_files, name, expected
):
    with pytest.raises(FileRejected) as rejected:
        receive(sessions, settings, name, xlsx_files.example(name))
    assert rejected.value.code == "file_rejected"
    assert [(p.rule, p.code) for p in rejected.value.problems] == expected
    assert stored_files(settings) == []


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("valid.xlsx", None),
        ("reused-export.xlsx", None),
        ("not-xlsx.csv", [(F1, NOT_XLSX)]),
        ("wrong-template.xlsx", [(F2, MISSING_COLUMN), (F3, MISSING_EXPORT_ID)]),
        ("empty.xlsx", [(F4, NO_JOB_ROWS)]),
        ("unknown", [(F3, UNKNOWN_EXPORT_ID)]),
        ("older-export.xlsx", [(F5, OLDER_EXPORT)]),
        ("second", SUPPLIER_HAS_PENDING_IMPORT),
    ],
)
def test_fr17_job_and_export_data_unchanged_after_any_upload(
    sessions, settings, xlsx_files, name, expected
):
    if name == "second":
        receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    before = snapshot(sessions)
    assert before["job"] and before["export"] and before["export_row"]
    if name == "unknown":
        file_name, data = "x.xlsx", with_export_id(xlsx_files, UNKNOWN_ID)
    elif name == "second":
        file_name, data = "valid.xlsx", xlsx_files.example("valid.xlsx")
    else:
        file_name, data = name, xlsx_files.example(name)
    if expected is None:
        rows = {"valid.xlsx": 6, "reused-export.xlsx": 3}[file_name]
        assert receive(sessions, settings, file_name, data).row_count == rows
    elif expected == SUPPLIER_HAS_PENDING_IMPORT:
        with pytest.raises(SupplierHasPendingImport):
            receive(sessions, settings, file_name, data)
    else:
        with pytest.raises(FileRejected) as rejected:
            receive(sessions, settings, file_name, data)
        assert [(p.rule, p.code) for p in rejected.value.problems] == expected
    assert snapshot(sessions) == before


def test_failed_save_leaves_no_file(sessions, settings, xlsx_files, monkeypatch):
    def failing_replace(source, target):
        raise OSError("disk full")

    monkeypatch.setattr(imports_module.os, "replace", failing_replace)
    with pytest.raises(AppError) as failed:
        receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    assert failed.value.code == UPLOAD_FAILED
    assert isinstance(failed.value.__cause__, OSError)
    assert stored_files(settings) == []
    assert imports(sessions) == []


def test_reset_empties_the_upload_folder(sessions, settings, xlsx_files):
    receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    assert len(stored_files(settings)) == 1
    sessions.kw["bind"].dispose()
    reset_database(settings)
    assert stored_files(settings) == []


# Story 3.2: F5, the pending import and the one-pending rule.


def test_fr11_accepted_file_is_a_pending_import_with_its_raw_cells(sessions, settings, xlsx_files):
    """ACCEPTED: supplier, Export ID, file name, time, user, stored name, typed raw cells."""
    data = xlsx_files.example("valid.xlsx")
    accepted = receive(sessions, settings, "valid.xlsx", data)
    with sessions() as session:
        stored = session.get(PendingImport, accepted.import_id)
        assert stored.supplier_id == ALFA
        assert stored.export_id == ALFA_LATEST_EXPORT.export_id
        assert stored.state == PENDING
        assert stored.file_name == "valid.xlsx"
        assert stored.stored_name == accepted.stored_name
        assert stored.uploaded_at == NOW
        assert stored.user == USER
        cells = session.execute(
            select(
                ImportCell.row_number, ImportCell.field, ImportCell.kind, ImportCell.value
            ).where(ImportCell.import_id == accepted.import_id)
        ).all()
    assert [path.name for path in stored_files(settings)] == [accepted.stored_name]
    content = read_supplier_file("valid.xlsx", data)
    # One typed raw cell per row and file column.
    assert len(cells) == len(content.rows) * len(FILE_FIELDS) == 6 * len(FILE_FIELDS)
    expected = {
        (row.row_number, key): cell for row in content.rows for key, cell in row.cells.items()
    }
    assert {(row, field): raw_from_text(kind, value) for row, field, kind, value in cells} == (
        expected
    )


def test_ad3_stored_cells_of_valid_xlsx_equal_the_readers_raw_cells(sessions, settings, xlsx_files):
    data = xlsx_files.example("valid.xlsx")
    accepted = receive(sessions, settings, "valid.xlsx", data)
    with sessions() as session:
        rows = get_import_rows(session, accepted.import_id)
    assert rows == read_supplier_file("valid.xlsx", data).rows
    # Typed and lossless, not only equal: a date stays a datetime, a number a Decimal.
    for stored, read in zip(rows, read_supplier_file("valid.xlsx", data).rows, strict=True):
        for key, cell in read.cells.items():
            assert repr(stored.cells[key]) == repr(cell), (read.row_number, key)


def test_fr11_pending_import_survives_a_restart(sessions, settings, xlsx_files):
    """Acceptance: after a restart it is still listed and its cells read back equal."""
    data = xlsx_files.example("valid.xlsx")
    accepted = receive(sessions, settings, "valid.xlsx", data)
    sessions.kw["bind"].dispose()
    restarted = init_database(settings)
    try:
        with restarted() as session:
            listed = list_pending_imports(session)
            rows = get_import_rows(session, accepted.import_id)
    finally:
        restarted.kw["bind"].dispose()
    assert [(item.id, item.supplier_name, item.export_id, item.file_name) for item in listed] == [
        (accepted.import_id, "Leverandør Alfa", ALFA_LATEST_EXPORT.export_id, "valid.xlsx")
    ]
    assert listed[0].uploaded_at == NOW
    assert listed[0].row_count == 6
    assert rows == read_supplier_file("valid.xlsx", data).rows


def test_f5_older_export_is_rejected_and_nothing_is_stored(sessions, settings, xlsx_files):
    """OLDER."""
    with pytest.raises(FileRejected) as rejected:
        receive(sessions, settings, "older-export.xlsx", xlsx_files.example("older-export.xlsx"))
    assert [(p.rule, p.code, p.values) for p in rejected.value.problems] == [
        (
            F5,
            OLDER_EXPORT,
            {
                "export_id": ALFA_FIRST_EXPORT.export_id,
                "latest_export_id": ALFA_LATEST_EXPORT.export_id,
                "supplier": "Leverandør Alfa",
            },
        )
    ]
    assert imports(sessions) == []
    assert cell_count(sessions) == 0
    assert stored_files(settings) == []


def test_f5_export_with_an_approved_import_is_rejected(
    sessions, settings, xlsx_files, approved_import
):
    """REUSED: an approved import of Beta's latest export, set up in test data."""
    approved_id = approved_import(sessions, BETA_EXPORT.export_id)
    before = imports(sessions)
    with pytest.raises(FileRejected) as rejected:
        receive(sessions, settings, "reused-export.xlsx", xlsx_files.example("reused-export.xlsx"))
    assert [(p.rule, p.code, p.values) for p in rejected.value.problems] == [
        (F5, EXPORT_ALREADY_APPROVED, {"export_id": BETA_EXPORT.export_id})
    ]
    assert imports(sessions) == before
    assert [row[0] for row in before] == [approved_id]
    assert cell_count(sessions) == 0
    assert stored_files(settings) == []


def test_f5_reused_export_is_accepted_after_a_plain_reset(sessions, settings, xlsx_files):
    """REUSED_AFTER_RESET: the seed has no approved import."""
    accepted = receive(
        sessions, settings, "reused-export.xlsx", xlsx_files.example("reused-export.xlsx")
    )
    assert (accepted.export_id, accepted.supplier_name, accepted.row_count) == (
        BETA_EXPORT.export_id,
        "Leverandør Beta",
        3,
    )
    assert [(row[1], row[3]) for row in imports(sessions)] == [(BETA, PENDING)]


def test_fr11_second_upload_for_a_supplier_is_refused(sessions, settings, xlsx_files):
    """SECOND: the refusal carries the pending import's id; nothing is stored."""
    data = xlsx_files.example("valid.xlsx")
    first = receive(sessions, settings, "valid.xlsx", data)
    before, cells = imports(sessions), cell_count(sessions)
    with pytest.raises(SupplierHasPendingImport) as refused:
        receive(sessions, settings, "valid-igjen.xlsx", data)
    assert refused.value.code == SUPPLIER_HAS_PENDING_IMPORT
    assert refused.value.import_id == first.import_id
    assert refused.value.supplier_name == "Leverandør Alfa"
    assert imports(sessions) == before
    assert cell_count(sessions) == cells
    assert [path.name for path in stored_files(settings)] == [first.stored_name]


def test_fr11_another_supplier_is_not_blocked(sessions, settings, xlsx_files):
    receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    receive(sessions, settings, "reused-export.xlsx", xlsx_files.example("reused-export.xlsx"))
    assert sorted(row[1] for row in imports(sessions)) == [ALFA, BETA]


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("wrong-template.xlsx", [(F2, MISSING_COLUMN), (F3, MISSING_EXPORT_ID)]),
        ("empty.xlsx", [(F4, NO_JOB_ROWS)]),
        ("not-xlsx.csv", [(F1, NOT_XLSX)]),
        ("older-export.xlsx", [(F5, OLDER_EXPORT)]),
        ("unknown", [(F3, UNKNOWN_EXPORT_ID)]),
    ],
)
def test_fr12_file_rule_comes_before_the_pending_refusal(
    sessions, settings, xlsx_files, name, expected
):
    """ORDER: Alfa has a pending import, and the F rule is still the answer."""
    receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    before = imports(sessions)
    if name == "unknown":
        file_name, data = "x.xlsx", with_export_id(xlsx_files, UNKNOWN_ID)
    else:
        file_name, data = name, xlsx_files.example(name)
    with pytest.raises(FileRejected) as rejected:
        receive(sessions, settings, file_name, data)
    assert [(p.rule, p.code) for p in rejected.value.problems] == expected
    assert imports(sessions) == before


def test_f5_approved_import_comes_before_the_pending_refusal(
    sessions, settings, xlsx_files, approved_import
):
    """ORDER for «already approved»: Beta has both a pending and an approved import."""
    receive(sessions, settings, "reused-export.xlsx", xlsx_files.example("reused-export.xlsx"))
    approved_import(sessions, BETA_EXPORT.export_id)
    with pytest.raises(FileRejected) as rejected:
        receive(sessions, settings, "reused-export.xlsx", xlsx_files.example("reused-export.xlsx"))
    assert [(p.rule, p.code) for p in rejected.value.problems] == [(F5, EXPORT_ALREADY_APPROVED)]


def test_fr11_two_uploads_at_the_same_time_give_one_pending_import(
    sessions, settings, xlsx_files, monkeypatch
):
    """RACE: both uploads pass the pending check before either writes. The one-pending
    index lets one commit; the other gets the SECOND refusal and leaves no file."""
    original = imports_module._pending_import_id
    both_checked = threading.Barrier(2, timeout=10)
    calls = []
    lock = threading.Lock()

    def check_then_wait(session, supplier_id):
        found = original(session, supplier_id)
        with lock:
            calls.append(found)
            first_two = len(calls) <= 2
        if first_two:  # the later read after the conflict does not wait
            both_checked.wait()
        return found

    monkeypatch.setattr(imports_module, "_pending_import_id", check_then_wait)
    data = xlsx_files.example("valid.xlsx")
    results: list[object] = [None, None]

    def upload(index):
        try:
            results[index] = receive(sessions, settings, f"samtidig-{index}.xlsx", data)
        except Exception as error:
            results[index] = error

    threads = [threading.Thread(target=upload, args=(index,)) for index in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert not any(thread.is_alive() for thread in threads)
    assert calls[:2] == [None, None]  # both saw no pending import
    accepted = [result for result in results if not isinstance(result, Exception)]
    refused = [result for result in results if isinstance(result, Exception)]
    assert len(accepted) == 1 and len(refused) == 1, results
    assert isinstance(refused[0], SupplierHasPendingImport)
    assert refused[0].import_id == accepted[0].import_id
    assert [(row[0], row[3]) for row in imports(sessions)] == [(accepted[0].import_id, PENDING)]
    assert cell_count(sessions) == 6 * len(FILE_FIELDS)
    assert [path.name for path in stored_files(settings)] == [accepted[0].stored_name]


def test_failed_commit_leaves_no_import_and_no_file(sessions, settings, xlsx_files):
    """SAVE_FAILS: the file is written, then the commit fails."""
    written = []

    def fail_commit(session):
        written.extend(stored_files(settings))
        raise OSError("disk I/O error")

    event.listen(sessions, "before_commit", fail_commit)
    try:
        with pytest.raises(AppError) as failed:
            receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    finally:
        event.remove(sessions, "before_commit", fail_commit)
    assert failed.value.code == UPLOAD_FAILED
    assert isinstance(failed.value.__cause__, OSError)
    assert len(written) == 1  # the file was there before the commit
    assert stored_files(settings) == []
    assert imports(sessions) == []
    assert cell_count(sessions) == 0


def test_fr11_pending_imports_are_listed_by_upload_time(sessions, settings, xlsx_files):
    later = Clock(DEMO_TODAY, datetime(2026, 11, 27, 11, 0))
    earlier = Clock(DEMO_TODAY, datetime(2026, 11, 27, 8, 0))
    receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"), later)
    receive(sessions, settings, "reused.xlsx", xlsx_files.example("reused-export.xlsx"), earlier)
    with sessions() as session:
        listed = list_pending_imports(session)
    assert [(item.supplier_name, item.uploaded_at, item.row_count) for item in listed] == [
        ("Leverandør Beta", earlier.now(), 3),
        ("Leverandør Alfa", later.now(), 6),
    ]


def test_fr11_only_pending_imports_are_listed(sessions, approved_import):
    approved_import(sessions, BETA_EXPORT.export_id)
    with sessions() as session:
        assert list_pending_imports(session) == []


def test_f5_latest_is_the_highest_number_not_the_latest_date(sessions, settings, xlsx_files):
    """A demo date set back gives Alfa a new export (highest number) with an earlier date."""
    with sessions() as session:
        newest = generate_supplier_file(
            session, ALFA, settings, Clock(date(2026, 11, 10)), USER
        ).export_id
    assert newest < ALFA_LATEST_EXPORT.export_id  # the newest export has the earlier date
    with pytest.raises(FileRejected) as rejected:
        receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    assert [(p.rule, p.code, p.values) for p in rejected.value.problems] == [
        (
            F5,
            OLDER_EXPORT,
            {
                "export_id": ALFA_LATEST_EXPORT.export_id,
                "latest_export_id": newest,
                "supplier": "Leverandør Alfa",
            },
        )
    ]
    data = (settings.export_dir / f"{newest}.xlsx").read_bytes()
    accepted = receive(sessions, settings, f"{newest}.xlsx", data)
    assert accepted.export_id == newest


def test_other_integrity_error_is_upload_failed_not_a_refusal(sessions, settings, xlsx_files):
    """Only the one-pending index means «already pending»; any other is a fault."""

    def fail_commit(session):
        raise IntegrityError("INSERT", {}, Exception("FOREIGN KEY constraint failed"))

    event.listen(sessions, "before_commit", fail_commit)
    try:
        with pytest.raises(AppError) as failed:
            receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    finally:
        event.remove(sessions, "before_commit", fail_commit)
    assert not isinstance(failed.value, SupplierHasPendingImport)
    assert failed.value.code == UPLOAD_FAILED
    assert imports(sessions) == []
    assert stored_files(settings) == []


def test_other_integrity_error_with_a_pending_import_is_still_upload_failed(
    sessions, settings, xlsx_files, monkeypatch
):
    """Even when the supplier has a pending import afterwards, a foreign key error is a fault."""
    first = receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))

    def fail_commit(session):
        raise IntegrityError("INSERT", {}, Exception("FOREIGN KEY constraint failed"))

    def nothing_pending(session, supplier_id):  # get past the check to the commit
        return None

    monkeypatch.setattr(imports_module, "_pending_import_id", nothing_pending)
    event.listen(sessions, "before_commit", fail_commit)
    try:
        with pytest.raises(AppError) as failed:
            receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    finally:
        event.remove(sessions, "before_commit", fail_commit)
    assert failed.value.code == UPLOAD_FAILED
    assert [row[0] for row in imports(sessions)] == [first.import_id]
    assert [path.name for path in stored_files(settings)] == [first.stored_name]


# --- Story 3.3: evaluating a pending import (FR-15a, AD-3, AD-14) --------------------------

TESTDATA = Path(__file__).resolve().parents[2] / "testdata"

# The supplier updates of `valid.xlsx`, as listed in `testdata/README.md`: (job, field, F).
VALID_UPDATES = {
    "PTS-0001": [Write("inspected", None, date(2026, 11, 23))],
    "PTS-0002": [
        Write("welded", None, date(2026, 11, 24)),
        Write("weight", None, Decimal("64.5")),
    ],
    "PTS-0003": [
        Write("material", None, date(2026, 11, 21)),
        Write("expected_delivery_date", None, date(2026, 12, 16)),
    ],
    "PTS-0004": [
        Write("painted", None, date(2026, 11, 25)),
        Write("comment", None, "Klar for sluttkontroll i uke 49."),
    ],
    "PTS-0005": [],
    "PTS-0006": [],
}


def evaluate(sessions, import_id):
    with sessions() as session:
        return evaluate_pending_import(session, import_id)


def full_snapshot(sessions) -> dict:
    """Every row of every table, the import tables included."""
    with sessions() as session:
        return {
            table.name: sorted(tuple(row) for row in session.execute(select(table)))
            for table in Base.metadata.sorted_tables
        }


def test_fr15a_valid_xlsx_write_list_equals_the_readme(sessions, settings, xlsx_files):
    accepted = receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    evaluation = evaluate(sessions, accepted.import_id)
    assert [(row.row_number, row.job_id) for row in evaluation.rows] == [
        (number, f"PTS-000{number - 1}") for number in range(2, 8)
    ]
    assert all(row.match is Match.MATCHED for row in evaluation.rows)
    assert {row.job_id: list(row.writes) for row in evaluation.rows} == VALID_UPDATES
    weight = next(row for row in evaluation.rows if row.job_id == "PTS-0002").writes[1]
    assert weight.field == "weight" and str(weight.new) == "64.5"
    # In Core only cases 1 and 2 occur; no file value of valid.xlsx is invalid.
    for row in evaluation.rows:
        written = {write.field for write in row.writes}
        for key, comparison in row.fields.items():
            assert comparison.case is (Case.APPLIED if key in written else Case.NO_CHANGE), key


def test_fr15a_current_job_value_is_read_live(sessions, settings, xlsx_files):
    """D is the job as it is now: a change in PTS after the upload gives cases 3 to 5."""
    accepted = receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    with sessions() as session, session.begin():
        session.get(Job, "PTS-0001").inspected = date(2026, 11, 23)  # = F: case 5
        session.get(Job, "PTS-0002").welded = date(2026, 11, 26)  # ≠ F: case 4
        session.get(Job, "PTS-0005").painted = date(2026, 11, 26)  # F = E: case 3
    rows = {row.job_id: row for row in evaluate(sessions, accepted.import_id).rows}
    assert rows["PTS-0001"].fields["inspected"].case is Case.ALREADY_EQUAL
    assert rows["PTS-0002"].fields["welded"].case is Case.CONFLICT
    assert rows["PTS-0005"].fields["painted"].case is Case.PTS_KEPT
    assert rows["PTS-0001"].writes == ()
    assert rows["PTS-0002"].writes == (Write("weight", None, Decimal("64.5")),)
    assert rows["PTS-0005"].writes == ()


def test_fr15a_rows_without_a_comparable_job_are_marked(sessions, settings, xlsx_files):
    def change(sheet):
        sheet.cell(row=2, column=3).value = "PTS-0099"  # unknown
        sheet.cell(row=3, column=3).value = "PTS-0007"  # Beta's job
        sheet.cell(row=4, column=3).value = "PTS-0009"  # moved to Alfa below

    assert FILE_FIELDS[2].key == "job_id"
    data = xlsx_files.edit(xlsx_files.example("valid.xlsx"), change)
    accepted = receive(sessions, settings, "x.xlsx", data)
    with sessions() as session, session.begin():
        alfa = session.scalar(select(Supplier.id).where(Supplier.name == "Leverandør Alfa"))
        session.get(Job, "PTS-0009").supplier_id = alfa
    rows = evaluate(sessions, accepted.import_id).rows
    assert [(row.job_id, row.match) for row in rows[:3]] == [
        ("PTS-0099", Match.UNKNOWN_JOB),
        ("PTS-0007", Match.OTHER_SUPPLIER),
        ("PTS-0009", Match.NOT_IN_EXPORT),
    ]
    assert all(row.fields == {} and row.writes == () for row in rows[:3])
    assert all(row.match is Match.MATCHED for row in rows[3:])


def test_unknown_import_id_is_refused(sessions):
    with pytest.raises(AppError) as refused:
        evaluate(sessions, 999)
    assert refused.value.code == UNKNOWN_IMPORT


# Files accepted as imports: the two correct ones and those whose rows the row rules reject.
ACCEPTED_EXAMPLES = (
    "valid.xlsx",
    "reused-export.xlsx",
    "invalid-stopped.xlsx",
    "invalid-date.xlsx",
    "invalid-weight.xlsx",
    "invalid-comment.xlsx",
    "unknown-job.xlsx",
    "duplicate-job-id.xlsx",
    "revision-mismatch.xlsx",
    "locked-field-changed.xlsx",
    "delay.xlsx",
    "stage-out-of-order.xlsx",
    "missing-job.xlsx",
)


EXAMPLES = sorted(path for path in TESTDATA.iterdir() if path.suffix in (".xlsx", ".csv"))


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: path.name)
def test_fr17_upload_and_evaluation_leave_job_data_unchanged(sessions, settings, path):
    """Every example file: an accepted one is evaluated too; only the import tables change."""
    before = snapshot(sessions)
    try:
        accepted = receive(sessions, settings, path.name, path.read_bytes())
    except FileRejected:
        assert path.name not in ACCEPTED_EXAMPLES
        assert snapshot(sessions) == before
        return
    assert path.name in ACCEPTED_EXAMPLES
    uploaded = full_snapshot(sessions)
    evaluation = evaluate(sessions, accepted.import_id)
    assert len(evaluation.rows) == accepted.row_count
    assert evaluate(sessions, accepted.import_id) == evaluation  # computed the same again
    assert full_snapshot(sessions) == uploaded
    assert snapshot(sessions) == before


def test_fr17_every_example_is_checked():
    assert {path.name for path in EXAMPLES} >= {*ACCEPTED_EXAMPLES, "not-xlsx.csv"}


# --- Story 3.4: the change view of a pending import (FR-15a, AD-3, AD-14) ------------------


def change_view(sessions, import_id):
    with sessions() as session:
        return get_change_view(session, import_id)


def test_fr15a_change_view_of_valid_xlsx(sessions, settings, xlsx_files):
    accepted = receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    found = change_view(sessions, accepted.import_id)
    assert (found.import_id, found.file_name, found.supplier_name, found.export_id) == (
        accepted.import_id,
        "valid.xlsx",
        "Leverandør Alfa",
        "EXP-20261120-0003",
    )
    assert (found.uploaded_at, found.row_count) == (NOW, 6)
    view = found.view
    assert {job.job_id: list(job.writes) for job in view.changed} == {
        job_id: writes for job_id, writes in VALID_UPDATES.items() if writes
    }
    assert view.unchanged == ("PTS-0005", "PTS-0006")
    counts = (view.changed_count, view.unchanged_count, view.rejected_count, view.warning_count)
    assert counts == (4, 2, 0, 0)


def test_fr15a_change_view_is_computed_live(sessions, settings, xlsx_files):
    """LIVE: D is read again on every call. A write is case 2, where D = E, so a field
    changed in PTS after the upload leaves the write list (case 4 or 5; conflicts are
    Extension) and the view and counts follow."""
    accepted = receive(sessions, settings, "valid.xlsx", xlsx_files.example("valid.xlsx"))
    with sessions() as session, session.begin():
        session.get(Job, "PTS-0001").inspected = date(2026, 11, 23)  # = F: case 5
        session.get(Job, "PTS-0002").weight = Decimal("70")  # ≠ F: case 4
    view = change_view(sessions, accepted.import_id).view
    changed = {job.job_id: job.writes for job in view.changed}
    assert "PTS-0001" not in changed
    assert changed["PTS-0002"] == (Write("welded", None, date(2026, 11, 24)),)
    assert view.unchanged == ("PTS-0001", "PTS-0005", "PTS-0006")
    assert (view.changed_count, view.unchanged_count) == (3, 3)


@pytest.mark.parametrize("import_id", [999, 0, -1, 2**63, 10**30])
def test_change_view_of_an_unknown_import_is_refused(sessions, import_id):
    with pytest.raises(AppError) as refused:
        change_view(sessions, import_id)
    assert refused.value.code == UNKNOWN_IMPORT


def test_change_view_of_a_decided_import_is_refused(sessions, approved_import):
    """A decided import is shown from its log snapshot (Epic 4), never live."""
    approved_id = approved_import(sessions, BETA_EXPORT.export_id)
    with pytest.raises(AppError) as refused:
        change_view(sessions, approved_id)
    assert refused.value.code == UNKNOWN_IMPORT


@pytest.mark.parametrize("name", ACCEPTED_EXAMPLES)
def test_fr17_change_view_reads_only(sessions, settings, name):
    accepted = receive(sessions, settings, name, (TESTDATA / name).read_bytes())
    before = full_snapshot(sessions)
    first = change_view(sessions, accepted.import_id)
    assert change_view(sessions, accepted.import_id) == first
    assert full_snapshot(sessions) == before

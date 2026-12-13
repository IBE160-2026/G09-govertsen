"""FR-6, FR-8, AD-5, AD-13, AD-15: generating a supplier file on a temporary SQLite file."""

from datetime import date, datetime
from decimal import Decimal

import pytest
from openpyxl import load_workbook
from sqlalchemy import create_engine, event, func, select, text

import pts.services.exports as exports_module
from pts.clock import Clock
from pts.db.tables import Export, ExportRow, HistoryEntry, Job
from pts.domain.fields import (
    CHOICE_LABELS,
    FILE_FIELDS,
    YES_NO_LABELS,
    FieldType,
    canonical_from_text,
)
from pts.services.errors import AppError
from pts.services.exports import (
    EXPORT_FAILED,
    NO_OPEN_JOBS,
    UNKNOWN_SUPPLIER,
    export_file_path,
    generate_supplier_file,
    get_export,
    list_suppliers_with_last_export,
)
from pts.services.jobs import create_job, get_job_detail
from pts.services.seed import (
    ALFA,
    ALFA_FIRST_EXPORT,
    ALFA_LATEST_EXPORT,
    BETA,
    BETA_EXPORT,
    OLD_SCHEMA,
    init_database,
    reset_database,
)

USER = "Planlegger (demo)"
EXPORT_DAY = date(2026, 12, 13)
CLOCK = Clock(EXPORT_DAY)
HEADERS = [spec.label for spec in FILE_FIELDS]


@pytest.fixture
def sessions(settings):
    sessions = init_database(settings)
    yield sessions
    sessions.kw["bind"].dispose()


def add_job(sessions, supplier=ALFA, room="0101", drawing="DEMO-1001", **values) -> str:
    data = {
        "room": room,
        "area": "Område A",
        "drawing_number": drawing,
        "revision": "A",
        "supplier": str(supplier),
        "due_date": "09.12.2026",
    }
    with sessions() as session:
        job_id = create_job(session, data, USER)
    if values:
        with sessions.begin() as session:
            job = session.get(Job, job_id)
            for key, value in values.items():
                setattr(job, key, value)
    return job_id


def generate(sessions, settings, supplier=ALFA, clock=CLOCK):
    with sessions() as session:
        return generate_supplier_file(session, supplier, settings, clock, USER)


def read_file(settings, export_id):
    sheet = load_workbook(settings.export_dir / f"{export_id}.xlsx")["Jobber"]
    rows = list(sheet.iter_rows(values_only=False))
    return rows[0], rows[1:]


def column(rows, label) -> list:
    index = HEADERS.index(label)
    return [row[index].value for row in rows]


def count(sessions, table) -> int:
    with sessions() as session:
        return session.scalar(select(func.count()).select_from(table))


def test_fr6_one_supplier_only_its_open_jobs(sessions, settings):
    alfa = [add_job(sessions, ALFA), add_job(sessions, ALFA, room="0102")]
    add_job(sessions, BETA)
    result = generate(sessions, settings, ALFA)
    assert (result.supplier_name, result.job_count) == ("Leverandør Alfa", 2)
    _, rows = read_file(settings, result.export_id)
    assert column(rows, "Jobb-ID") == alfa
    assert set(column(rows, "Leverandør")) == {"Leverandør Alfa"}


def test_fr6_order_by_room_then_drawing_then_job_id(sessions, settings):
    first = add_job(sessions, room="0102", drawing="DEMO-B")
    second = add_job(sessions, room="0101", drawing="DEMO-B")
    third = add_job(sessions, room="0101", drawing="demo-a")
    fourth = add_job(sessions, room="0101", drawing="DEMO-A")
    result = generate(sessions, settings)
    _, rows = read_file(settings, result.export_id)
    assert column(rows, "Jobb-ID") == [third, fourth, second, first]


def test_fr7_sheet_and_headers(sessions, settings):
    add_job(sessions)
    result = generate(sessions, settings)
    workbook = load_workbook(settings.export_dir / f"{result.export_id}.xlsx")
    assert workbook.sheetnames == ["Instruksjoner", "Jobber", "Lister"]
    header, _ = read_file(settings, result.export_id)
    assert [cell.value for cell in header] == [
        "Eksport-ID",
        "Eksportdato",
        "Jobb-ID",
        "Rom",
        "Tegningsnummer",
        "Revisjon",
        "Revisjonsmerknad",
        "Leverandør",
        "Frist",
        "Material",
        "Sveiset",
        "Kontrollert",
        "Sandblåst",
        "Malt",
        "Sluttkontroll",
        "Vekt (kg)",
        "Stoppet",
        "Årsak til stopp",
        "Forventet dato levert",
        "Kommentar / avviksbeskrivelse",
    ]


def test_fr8_values_are_typed_cells_read_back_with_openpyxl(sessions, settings):
    add_job(
        sessions,
        material=date(2026, 11, 18),
        welded=date(2026, 11, 20),
        weight=Decimal("42.5"),
        stopped=True,
        stop_reason="missing_material",
        comment="=SUM(A1)",
    )
    result = generate(sessions, settings)
    _, [row] = read_file(settings, result.export_id)
    cells = dict(zip(HEADERS, row, strict=True))
    assert cells["Material"].is_date and cells["Material"].value.date() == date(2026, 11, 18)
    assert cells["Sveiset"].value.date() == date(2026, 11, 20)
    assert cells["Material"].number_format == "dd.mm.yyyy"
    for later in ("Kontrollert", "Sandblåst", "Malt", "Sluttkontroll"):
        assert cells[later].value is None
    assert cells["Vekt (kg)"].data_type == "n" and cells["Vekt (kg)"].value == 42.5
    assert cells["Stoppet"].value == "Ja"
    assert cells["Årsak til stopp"].value == "Mangler materiale"
    assert (
        cells["Kommentar / avviksbeskrivelse"].value,
        cells["Kommentar / avviksbeskrivelse"].data_type,
    ) == ("=SUM(A1)", "s")
    assert (cells["Rom"].value, cells["Rom"].data_type) == ("0101", "s")
    assert cells["Frist"].value.date() == date(2026, 12, 9)
    assert cells["Revisjonsmerknad"].value is None
    assert cells["Forventet dato levert"].value is None


def test_fr8_a_job_not_stopped_shows_nei(sessions, settings):
    add_job(sessions)
    result = generate(sessions, settings)
    _, rows = read_file(settings, result.export_id)
    assert column(rows, "Stoppet") == ["Nei"]
    assert column(rows, "Årsak til stopp") == [None]


def test_fr6_export_id_and_date_same_on_every_row_and_unique(sessions, settings):
    add_job(sessions)
    add_job(sessions, room="0102")
    add_job(sessions, BETA)
    first = generate(sessions, settings)
    other = generate(sessions, settings, BETA)
    second = generate(sessions, settings)
    assert (first.export_id, other.export_id, second.export_id) == (
        "EXP-20261213-0001",
        "EXP-20261213-0002",
        "EXP-20261213-0003",
    )
    for result in (first, second):
        _, rows = read_file(settings, result.export_id)
        assert column(rows, "Eksport-ID") == [result.export_id] * 2
        assert {value.date() for value in column(rows, "Eksportdato")} == {EXPORT_DAY}
    with sessions() as session:
        numbers = session.execute(
            select(Export.export_id, Export.supplier_id, Export.number).order_by(Export.export_id)
        ).all()
    assert [tuple(row) for row in numbers] == [
        ("EXP-20261213-0001", ALFA, 1),
        ("EXP-20261213-0002", BETA, 1),
        ("EXP-20261213-0003", ALFA, 2),
    ]


def test_ad5_stored_rows_equal_the_file_cells(sessions, settings):
    add_job(sessions, material=date(2026, 11, 18), weight=Decimal("42.5"), comment="=SUM(A1)")
    add_job(sessions, room="0102", stopped=True, stop_reason="other", comment="Se tegning")
    result = generate(sessions, settings)
    _, rows = read_file(settings, result.export_id)
    with sessions() as session:
        stored = {
            (row.job_id, row.field): row.value
            for row in session.scalars(
                select(ExportRow).where(ExportRow.export_id == result.export_id)
            )
        }
    assert len(stored) == len(rows) * len(FILE_FIELDS)
    for row in rows:
        job_id = row[HEADERS.index("Jobb-ID")].value
        for spec, cell in zip(FILE_FIELDS, row, strict=True):
            value = canonical_from_text(spec.type, stored[(job_id, spec.key)])
            if spec.type is FieldType.DATE and value is not None:
                assert cell.value.date() == value, spec.key
            elif spec.type is FieldType.DECIMAL and value is not None:
                assert Decimal(str(cell.value)) == value, spec.key
            elif spec.type is FieldType.YES_NO:
                assert cell.value == YES_NO_LABELS[value], spec.key
            elif spec.type is FieldType.CHOICE and value is not None:
                assert cell.value == CHOICE_LABELS[spec.key][value], spec.key
            else:
                assert cell.value == value, spec.key


def test_ad15_export_records_the_last_history_sequence_number(sessions, settings):
    job_id = add_job(sessions)
    add_job(sessions, BETA)
    assert generate(sessions, settings, BETA).export_id  # no history yet
    with sessions.begin() as session:
        for seq in (1, 2):
            session.add(
                HistoryEntry(
                    seq=seq,
                    job_id=job_id,
                    source="import",
                    import_id=None,
                    user=USER,
                    time=datetime(2026, 12, 1, 9, 0),
                    field="material",
                    old_value=None,
                    new_value="2026-11-18",
                )
            )
    result = generate(sessions, settings)
    with sessions() as session:
        recorded = dict(session.execute(select(Export.export_id, Export.last_history_seq)).all())
    assert recorded == {"EXP-20261213-0001": 0, result.export_id: 2}


def test_ad5_export_records_user_and_file(sessions, settings):
    add_job(sessions)
    result = generate(sessions, settings)
    with sessions() as session:
        export = session.get(Export, result.export_id)
        assert (export.user, export.export_date, export.file_name) == (
            USER,
            EXPORT_DAY,
            f"{result.export_id}.xlsx",
        )
        assert export_file_path(session, settings, result.export_id) == (
            settings.export_dir / f"{result.export_id}.xlsx"
        )
    assert sorted(path.name for path in settings.export_dir.iterdir()) == [export.file_name]


def test_fr6_delivered_and_closed_jobs_are_not_in_the_file(sessions, settings):
    open_job = add_job(sessions)
    add_job(sessions, delivered_date=date(2026, 12, 1))
    add_job(sessions, closed_by_hand=True)
    result = generate(sessions, settings)
    _, rows = read_file(settings, result.export_id)
    assert column(rows, "Jobb-ID") == [open_job]
    assert result.job_count == 1


def assert_nothing_stored(sessions, settings):
    assert count(sessions, Export) == 0
    assert count(sessions, ExportRow) == 0
    assert not settings.export_dir.exists() or list(settings.export_dir.iterdir()) == []


@pytest.mark.parametrize("closed", [{}, {"closed_by_hand": True}])
def test_fr6_no_open_jobs_stores_nothing(sessions, settings, closed):
    if closed:
        add_job(sessions, **closed)
    add_job(sessions, BETA)
    with pytest.raises(AppError) as raised:
        generate(sessions, settings, ALFA)
    assert raised.value.code == NO_OPEN_JOBS
    assert_nothing_stored(sessions, settings)
    # The Export ID number was not used up.
    assert generate(sessions, settings, BETA).export_id == "EXP-20261213-0001"


def test_unknown_supplier_is_refused(sessions, settings):
    with pytest.raises(AppError) as raised:
        generate(sessions, settings, 99)
    assert raised.value.code == UNKNOWN_SUPPLIER
    assert_nothing_stored(sessions, settings)


def test_ad5_failed_file_save_leaves_no_export_and_no_file(sessions, settings, monkeypatch):
    add_job(sessions)

    def failing_replace(source, target):
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(exports_module.os, "replace", failing_replace)
        with pytest.raises(AppError) as raised:
            generate(sessions, settings)
    assert raised.value.code == EXPORT_FAILED
    assert isinstance(raised.value.__cause__, OSError)
    assert_nothing_stored(sessions, settings)
    assert generate(sessions, settings).export_id == "EXP-20261213-0001"


def test_ad5_failed_commit_leaves_no_export_and_no_file(sessions, settings):
    add_job(sessions)
    saved_before_commit = []

    def failing_commit(session):
        saved_before_commit.extend(settings.export_dir.iterdir())
        raise RuntimeError("commit failed")

    with sessions() as session:
        event.listen(session, "before_commit", failing_commit)
        with pytest.raises(AppError) as raised:
            generate_supplier_file(session, ALFA, settings, CLOCK, USER)
    assert raised.value.code == EXPORT_FAILED
    assert [path.name for path in saved_before_commit] == ["EXP-20261213-0001.xlsx"]
    assert_nothing_stored(sessions, settings)
    assert generate(sessions, settings).export_id == "EXP-20261213-0001"


def test_ad5_failed_build_leaves_no_export_and_no_file(sessions, settings, monkeypatch):
    add_job(sessions)

    def failing_build(rows):
        raise ValueError("bad cell")

    monkeypatch.setattr(exports_module, "supplier_file", failing_build)
    with pytest.raises(AppError) as raised:
        generate(sessions, settings)
    assert raised.value.code == EXPORT_FAILED
    assert_nothing_stored(sessions, settings)


def test_last_sent_for_supplier_and_jobs(sessions, settings):
    in_file = add_job(sessions)
    other = add_job(sessions, BETA)
    generate(sessions, settings, ALFA, Clock(date(2026, 12, 1)))
    generate(sessions, settings, ALFA)
    with sessions() as session:
        summary = {s.name: s.last_export_date for s in list_suppliers_with_last_export(session)}
        assert summary == {
            "Leverandør Alfa": EXPORT_DAY,
            "Leverandør Beta": None,
            "Leverandør Gamma": None,
        }
        assert get_job_detail(session, in_file).last_export_date == EXPORT_DAY
        assert get_job_detail(session, other).last_export_date is None


def test_latest_export_is_the_highest_number_not_the_latest_date(sessions, settings):
    # A demo date set back must not make an older export count as the latest one.
    job_id = add_job(sessions)
    generate(sessions, settings, ALFA, Clock(date(2026, 12, 13)))
    generate(sessions, settings, ALFA, Clock(date(2026, 12, 1)))
    with sessions() as session:
        [alfa, *_] = list_suppliers_with_last_export(session)
        assert alfa.last_export_date == date(2026, 12, 1)
        assert get_job_detail(session, job_id).last_export_date == date(2026, 12, 1)


def test_confirmation_data(sessions, settings):
    add_job(sessions)
    add_job(sessions, room="0102")
    result = generate(sessions, settings)
    with sessions() as session:
        export = get_export(session, settings, result.export_id)
        assert (export.supplier_name, export.export_date, export.job_count) == (
            "Leverandør Alfa",
            EXPORT_DAY,
            2,
        )
        assert (export.file_name, export.file_available) == (f"{result.export_id}.xlsx", True)
        assert get_export(session, settings, "EXP-20261213-9999") is None
        assert export_file_path(session, settings, "EXP-20261213-9999") is None


def test_ad2_reads_write_nothing(sessions, settings):
    add_job(sessions)
    result = generate(sessions, settings)
    before = settings.database_path.read_bytes()
    with sessions() as session:
        list_suppliers_with_last_export(session)
        get_export(session, settings, result.export_id)
        export_file_path(session, settings, result.export_id)
    assert settings.database_path.read_bytes() == before


def test_database_seeded_before_exports_is_refused_as_old(settings, sessions):
    sessions.kw["bind"].dispose()
    engine = create_engine(f"sqlite:///{settings.database_path}")
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM sequence WHERE name = 'export'"))
        connection.execute(text("DROP TABLE export_row"))
        connection.execute(text("DROP TABLE export"))
    engine.dispose()
    before = settings.database_path.read_bytes()
    with pytest.raises(AppError) as raised:
        init_database(settings)
    assert raised.value.code == OLD_SCHEMA
    assert settings.database_path.read_bytes() == before


def test_confirmation_data_says_when_the_file_is_gone(sessions, settings):
    add_job(sessions)
    result = generate(sessions, settings)
    (settings.export_dir / f"{result.export_id}.xlsx").unlink()
    with sessions() as session:
        assert get_export(session, settings, result.export_id).file_available is False
        assert export_file_path(session, settings, result.export_id) is None


def test_last_sent_on_a_job_that_moved_supplier_is_its_latest_export(sessions, settings):
    job_id = add_job(sessions, ALFA)
    generate(sessions, settings, ALFA, Clock(date(2026, 12, 1)))
    generate(sessions, settings, ALFA, Clock(date(2026, 12, 5)))
    with sessions.begin() as session:
        session.get(Job, job_id).supplier_id = BETA
    # Beta's first export has per-supplier number 1, below Alfa's 2, but it is the latest.
    generate(sessions, settings, BETA, Clock(date(2026, 12, 3)))
    with sessions() as session:
        assert get_job_detail(session, job_id).last_export_date == date(2026, 12, 3)
        numbers = session.execute(
            select(Export.supplier_id, Export.number, Export.sequence_number).order_by(
                Export.sequence_number
            )
        ).all()
    assert [tuple(row) for row in numbers] == [(ALFA, 1, 1), (ALFA, 2, 2), (BETA, 1, 3)]


def test_supplier_with_exports_but_no_open_jobs_keeps_its_last_sent_date(sessions, settings):
    job_id = add_job(sessions)
    generate(sessions, settings)
    with sessions.begin() as session:
        session.get(Job, job_id).closed_by_hand = True
    with pytest.raises(AppError):
        generate(sessions, settings)
    with sessions() as session:
        [alfa, *_] = list_suppliers_with_last_export(session)
    assert (alfa.name, alfa.last_export_date) == ("Leverandør Alfa", EXPORT_DAY)


def test_existing_file_with_the_export_name_is_never_overwritten(sessions, settings):
    add_job(sessions)
    settings.export_dir.mkdir()
    stray = settings.export_dir / "EXP-20261213-0001.xlsx"
    stray.write_bytes(b"an older file")
    with pytest.raises(AppError) as raised:
        generate(sessions, settings)
    assert raised.value.code == EXPORT_FAILED
    assert isinstance(raised.value.__cause__, FileExistsError)
    assert stray.read_bytes() == b"an older file"
    assert [path.name for path in settings.export_dir.iterdir()] == [stray.name]
    assert count(sessions, Export) == 0
    assert count(sessions, ExportRow) == 0


def test_reset_removes_the_generated_files(sessions, settings):
    add_job(sessions)
    generate(sessions, settings)
    (settings.export_dir / ".EXP-20261213-0002.xlsx.tmp").write_bytes(b"left over")
    sessions.kw["bind"].dispose()
    reset_database(settings)
    # Only the files of the seeded exports remain; the sequence starts again after them.
    seeded = [ALFA_FIRST_EXPORT, BETA_EXPORT, ALFA_LATEST_EXPORT]
    assert sorted(path.name for path in settings.export_dir.iterdir()) == [
        f"{demo.export_id}.xlsx" for demo in seeded
    ]
    fresh = init_database(settings)
    try:
        add_job(fresh)
        assert generate(fresh, settings).export_id == "EXP-20261213-0004"
    finally:
        fresh.kw["bind"].dispose()


def test_a_failing_cleanup_does_not_hide_the_original_error(
    sessions, settings, monkeypatch, caplog
):
    add_job(sessions)

    def failing_commit(session):
        raise RuntimeError("commit failed")

    def failing_unlink(self, missing_ok=False):
        raise PermissionError("file in use")

    monkeypatch.setattr(exports_module.Path, "unlink", failing_unlink)
    with sessions() as session:
        event.listen(session, "before_commit", failing_commit)
        with pytest.raises(AppError) as raised:
            generate_supplier_file(session, ALFA, settings, CLOCK, USER)
    assert raised.value.code == EXPORT_FAILED
    assert isinstance(raised.value.__cause__, RuntimeError)
    logged = [r for r in caplog.records if r.name == "pts" and r.levelname == "ERROR"]
    assert len(logged) == 1 and isinstance(logged[0].exc_info[1], PermissionError)
    monkeypatch.undo()
    assert count(sessions, Export) == 0

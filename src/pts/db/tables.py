"""SQLite tables. Created with `create_all`; there are no migrations in v1."""

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import (
    URL,
    Engine,
    ForeignKey,
    Index,
    String,
    TypeDecorator,
    UniqueConstraint,
    create_engine,
    event,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from pts.domain.imports import APPROVED, IMPORT_STATES, PENDING, REJECTED  # noqa: F401

JOB_SEQUENCE = "job"
EXPORT_SEQUENCE = "export"  # the `nnnn` of every Export ID, across suppliers and days


class DecimalText(TypeDecorator[Decimal]):
    """A Decimal stored as canonical decimal text, never as a float (AD-13)."""

    impl = String
    cache_ok = True

    def process_bind_param(self, value: Decimal | None, dialect) -> str | None:
        return None if value is None else str(value)

    def process_result_value(self, value: str | None, dialect) -> Decimal | None:
        return None if value is None else Decimal(value)


class Base(DeclarativeBase):
    pass


class Supplier(Base):
    __tablename__ = "supplier"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)


class Job(Base):
    """One column per registry field (supplier as `supplier_id`), plus the stored marks."""

    __tablename__ = "job"

    job_id: Mapped[str] = mapped_column(primary_key=True)
    room: Mapped[str]
    area: Mapped[str | None]
    drawing_number: Mapped[str]
    revision: Mapped[str]
    supplier_id: Mapped[int] = mapped_column(ForeignKey("supplier.id"))
    due_date: Mapped[date]
    material: Mapped[date | None]
    welded: Mapped[date | None]
    inspected: Mapped[date | None]
    blasted: Mapped[date | None]
    painted: Mapped[date | None]
    final_inspection: Mapped[date | None]
    weight: Mapped[Decimal | None] = mapped_column(DecimalText)
    stopped: Mapped[bool] = mapped_column(default=False)
    stop_reason: Mapped[str | None]  # English enum value, `STOP_REASONS`
    expected_delivery_date: Mapped[date | None]
    comment: Mapped[str | None]
    new_revision_mark: Mapped[bool] = mapped_column(default=False)
    revision_mismatch_flag: Mapped[bool] = mapped_column(default=False)
    delivered_date: Mapped[date | None]
    closed_by_hand: Mapped[bool] = mapped_column(default=False)
    created_by: Mapped[str]


class HistoryEntry(Base):
    """One changed field or one event of a job (AD-15). Append-only.

    `seq` orders all entries; "after an export" means a higher `seq`, never a later time.
    Values are canonical text (AD-13). `import_id` has no foreign key: the import log
    table arrives with the imports (Epic 3).
    """

    __tablename__ = "history_entry"
    __table_args__ = {"sqlite_autoincrement": True}  # a sequence number is never reused

    seq: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("job.job_id"), index=True)
    source: Mapped[str]  # one of `pts.domain.history.SOURCES`
    import_id: Mapped[int | None]
    user: Mapped[str]
    time: Mapped[datetime]
    field: Mapped[str | None]  # registry key; None for an event without a field
    old_value: Mapped[str | None]
    new_value: Mapped[str | None]


class Sequence(Base):
    """Named counters; `last_value` is the last number handed out."""

    __tablename__ = "sequence"

    name: Mapped[str] = mapped_column(primary_key=True)
    last_value: Mapped[int]


class Export(Base):
    """One generated supplier file (AD-5). Never updated or deleted.

    `number` counts the supplier's exports: "latest export" of a supplier is the highest
    number. `sequence_number` is the global `nnnn` of the Export ID, so it orders all
    exports, also of a job that moved to another supplier.
    `last_history_seq` is the highest history `seq` at export time (0 when there was
    none); "after the export" means a higher `seq` (AD-15).
    """

    __tablename__ = "export"
    __table_args__ = (UniqueConstraint("supplier_id", "number"),)

    export_id: Mapped[str] = mapped_column(primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("supplier.id"))
    number: Mapped[int]
    sequence_number: Mapped[int] = mapped_column(unique=True)
    export_date: Mapped[date]
    created_at: Mapped[datetime]
    user: Mapped[str]
    last_history_seq: Mapped[int]
    file_name: Mapped[str]  # in `Settings.export_dir`


class ExportRow(Base):
    """One cell of an export: a job's value for one file column, as canonical text (AD-13).

    `field` is a key of `FILE_FIELDS`. Never updated or deleted.
    """

    __tablename__ = "export_row"

    export_id: Mapped[str] = mapped_column(ForeignKey("export.export_id"), primary_key=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("job.job_id"), primary_key=True, index=True)
    field: Mapped[str] = mapped_column(primary_key=True)
    value: Mapped[str | None]


class PendingImport(Base):
    """One uploaded supplier file that passed F1–F5 (FR-11, AD-3).

    The file is kept in `Settings.upload_dir` as `stored_name`; `file_name` is the name the
    planner uploaded, shown only. Its cells are in `import_cell`. In Core a supplier has at
    most one import in state PENDING: the partial unique index holds that even for two
    uploads that commit at the same time.
    """

    __tablename__ = "pending_import"
    __table_args__ = (
        Index(
            "one_pending_import_per_supplier",
            "supplier_id",
            unique=True,
            sqlite_where=text(f"state = '{PENDING}'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    export_id: Mapped[str] = mapped_column(ForeignKey("export.export_id"), index=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("supplier.id"))
    state: Mapped[str]  # one of IMPORT_STATES
    file_name: Mapped[str]
    stored_name: Mapped[str] = mapped_column(unique=True)
    uploaded_at: Mapped[datetime]
    user: Mapped[str]


class ImportLog(Base):
    """One decided import (FR-21): who, when, what was decided and the view as it was.

    Self-contained and append-only: names are stored as they were, and `snapshot` is the
    JSON of `pts.domain.approval.snapshot`. Never updated or deleted.
    """

    __tablename__ = "import_log"

    import_id: Mapped[int] = mapped_column(ForeignKey("pending_import.id"), primary_key=True)
    decided_at: Mapped[datetime]
    user: Mapped[str]
    result: Mapped[str]  # APPROVED or REJECTED
    file_name: Mapped[str]
    export_id: Mapped[str]
    supplier_name: Mapped[str]
    uploaded_at: Mapped[datetime]
    changed_count: Mapped[int]
    rejected_count: Mapped[int]
    warning_count: Mapped[int]
    snapshot: Mapped[str]


class ImportCell(Base):
    """One raw cell of an import's file (AD-3, AD-13): a job row's value for one file column.

    `row_number` is the Excel row; `field` is a key of `FILE_FIELDS`. `kind` and `value` are
    the raw cell's text form (`pts.domain.cells.raw_to_text`). Never updated.
    """

    __tablename__ = "import_cell"

    import_id: Mapped[int] = mapped_column(ForeignKey("pending_import.id"), primary_key=True)
    row_number: Mapped[int] = mapped_column(primary_key=True)
    field: Mapped[str] = mapped_column(primary_key=True)
    kind: Mapped[str]  # a `pts.domain.cells.CellKind` value
    value: Mapped[str | None]


def make_engine(database_path: Path) -> Engine:
    engine = create_engine(URL.create("sqlite", database=str(database_path)))

    @event.listens_for(engine, "connect")
    def _enforce_foreign_keys(connection, _record) -> None:
        connection.execute("PRAGMA foreign_keys = ON")

    return engine


def create_tables(engine: Engine) -> None:
    Base.metadata.create_all(engine)


class ConflictChoice(Base):
    """The planner's choice for one conflict of a pending import (FR-15b). `seen` names the
    PTS values it was made on; the choice counts only while they are unchanged."""

    __tablename__ = "conflict_choice"

    import_id: Mapped[int] = mapped_column(ForeignKey("pending_import.id"), primary_key=True)
    row_number: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(primary_key=True)  # a registry key, or STOP_CONFLICT
    use_file: Mapped[bool]
    seen: Mapped[str]

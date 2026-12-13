"""SQLite tables. Created with `create_all`; there are no migrations in v1."""

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import (
    URL,
    Engine,
    ForeignKey,
    String,
    TypeDecorator,
    UniqueConstraint,
    create_engine,
    event,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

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


def make_engine(database_path: Path) -> Engine:
    engine = create_engine(URL.create("sqlite", database=str(database_path)))

    @event.listens_for(engine, "connect")
    def _enforce_foreign_keys(connection, _record) -> None:
        connection.execute("PRAGMA foreign_keys = ON")

    return engine


def create_tables(engine: Engine) -> None:
    Base.metadata.create_all(engine)

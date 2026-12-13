"""Supplier reads and the two supplier use cases (PRD FR-4). There is no delete."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from pts.db.tables import Supplier
from pts.domain.suppliers import validate_supplier_name
from pts.services.errors import AppError

INVALID_SUPPLIER = "invalid_supplier"
UNKNOWN_SUPPLIER = "unknown_supplier"


@dataclass(frozen=True)
class SupplierOption:
    id: int
    name: str


def list_suppliers(session: Session) -> list[SupplierOption]:
    rows = session.execute(select(Supplier.id, Supplier.name).order_by(Supplier.name))
    return [SupplierOption(id, name) for id, name in rows]


def create_supplier(session: Session, raw: object) -> str:
    """Create a supplier and return its name. Raises AppError(INVALID_SUPPLIER)."""
    with session.begin():
        name, error = validate_supplier_name(raw, session.scalars(select(Supplier.name)).all())
        if error:
            raise AppError(INVALID_SUPPLIER, {"name": error})
        session.add(Supplier(name=name))
    return name


def rename_supplier(session: Session, supplier_id: int, raw: object) -> str:
    """Give the supplier a new name and return it. Raises AppError(UNKNOWN_SUPPLIER) or
    AppError(INVALID_SUPPLIER)."""
    with session.begin():
        supplier = session.get(Supplier, supplier_id)
        if supplier is None:
            raise AppError(UNKNOWN_SUPPLIER)
        others = session.scalars(select(Supplier.name).where(Supplier.id != supplier_id)).all()
        name, error = validate_supplier_name(raw, others)
        if error:
            raise AppError(INVALID_SUPPLIER, {"name": error})
        supplier.name = name
    return name

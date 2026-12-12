"""Supplier reads for the screens. Reads only; nothing here writes."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from pts.db.tables import Supplier


@dataclass(frozen=True)
class SupplierOption:
    id: int
    name: str


def list_suppliers(session: Session) -> list[SupplierOption]:
    rows = session.execute(select(Supplier.id, Supplier.name).order_by(Supplier.name))
    return [SupplierOption(id, name) for id, name in rows]

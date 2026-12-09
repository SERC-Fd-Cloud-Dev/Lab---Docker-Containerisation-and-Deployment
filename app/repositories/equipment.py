"""Database operations behind the Equipment Status HTTP contract."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.equipment import Equipment


def list_equipment(session: Session) -> list[Equipment]:
    return list(session.scalars(select(Equipment).order_by(Equipment.id)))


def get_equipment(session: Session, equipment_id: int) -> Equipment | None:
    return session.get(Equipment, equipment_id)


def add_equipment(session: Session, fields: dict[str, str]) -> Equipment:
    equipment = Equipment(**fields)
    session.add(equipment)
    session.commit()
    session.refresh(equipment)
    return equipment


def update_equipment(session: Session, equipment: Equipment, changes: dict[str, str]) -> Equipment:
    for field, value in changes.items():
        setattr(equipment, field, value)
    session.commit()
    session.refresh(equipment)
    return equipment


def remove_equipment(session: Session, equipment: Equipment) -> None:
    session.delete(equipment)
    session.commit()

from enum import StrEnum

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class EquipmentStatus(StrEnum):
    OPERATIONAL = "operational"
    MAINTENANCE = "maintenance"
    OUT_OF_SERVICE = "out_of_service"


class Base(DeclarativeBase):
    pass


class Equipment(Base):
    __tablename__ = "equipment"
    __table_args__ = (
        CheckConstraint(
            "status IN ('operational', 'maintenance', 'out_of_service')",
            name="ck_equipment_status",
        ),
        # Keep SQLite IDs monotonic after a row is deleted, like PostgreSQL.
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    location: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20))

"""Create the Equipment Status table on SQLite or PostgreSQL."""

from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "equipment",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("location", sa.String(120), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.CheckConstraint(
            "status IN ('operational', 'maintenance', 'out_of_service')",
            name="ck_equipment_status",
        ),
        sqlite_autoincrement=True,
    )


def downgrade() -> None:
    op.drop_table("equipment")

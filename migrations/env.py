"""Run the same migration history against the database selected at runtime."""

from alembic import context
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import database_url
from app.db.session import make_engine
from app.models.equipment import Base

if context.is_offline_mode():
    context.configure(
        dialect_name=database_url().get_backend_name(),
        target_metadata=Base.metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = make_engine(database_url())
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=Base.metadata)
            with context.begin_transaction():
                context.run_migrations()
    except SQLAlchemyError:
        raise SystemExit("Migration failed. Check database reachability, credentials and schema permissions.") from None
    finally:
        engine.dispose()

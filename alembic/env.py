from alembic import context
from sqlalchemy import Connection

from app.core.config import Settings
from app.db import models  # Register all mapped tables before autogeneration.
from app.db.base import Base
from app.db.session import get_engine


def run_migrations(connection: Connection | None = None) -> None:
    if connection is None:
        context.configure(
            url=Settings().database_url,
            target_metadata=Base.metadata,
            literal_binds=True,
        )
    else:
        context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations()
elif "connection" in context.config.attributes:
    run_migrations(context.config.attributes["connection"])
else:
    with get_engine().connect() as connection:
        run_migrations(connection)

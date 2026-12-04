from alembic import context

import models  # noqa: F401  (registers tables on Base.metadata)
from db import Base, engine

# Autogenerate compares the database against this metadata.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    # `alembic upgrade head --sql` prints SQL instead of running it.
    context.configure(
        url=engine.url.render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

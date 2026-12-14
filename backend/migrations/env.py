from contextlib import nullcontext
from logging.config import fileConfig

from alembic import context

from app.database import Base, engine
from app.config import APP_ENV, DEMO_DATABASE

import app.models  # noqa: F401 - register all mappings for Alembic


config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline():

    context.configure(
        url=engine.url.render_as_string(
            hide_password=False
        ),
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():

    supplied = config.attributes.get("connection")
    with (nullcontext(supplied) if supplied is not None else engine.connect()) as connection:

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True
        )

        with context.begin_transaction():
            if APP_ENV in {"test", "production"}:
                target = connection.exec_driver_sql("SELECT current_database()").scalar_one()
                expected = "smartcommerce_test" if APP_ENV == "test" else DEMO_DATABASE
                if target != expected:
                    raise RuntimeError("Unsafe migration target")
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

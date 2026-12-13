# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""Alembic environment.

Run from the command line, it connects like memmer does, using the parameters in
memmer's configuration file. Code may instead provide a connection (that isn't
in a transaction) as ``config.attributes["connection"]``."""

from contextlib import contextmanager
from logging.config import fileConfig

from alembic import context
from sqlalchemy import Engine

from memmer.orm import Base
from memmer.utils import interactive_connect, load_config, ConnectionParameter

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)


def _foreign_key_violations(connection) -> set:
    return set(connection.exec_driver_sql("PRAGMA foreign_key_check").all())


@contextmanager
def _sqlite_foreign_keys_disabled(connection):
    """Batch mode replaces SQLite tables by copies. With enforced foreign keys,
    dropping the original would delete all rows referencing it (ON DELETE
    CASCADE).

    See https://alembic.sqlalchemy.org/en/latest/batch.html#dealing-with-referencing-foreign-keys
    """
    if connection.dialect.name != "sqlite":
        yield
        return

    enabled = connection.exec_driver_sql("PRAGMA foreign_keys").scalar()
    # The pragma is ignored within a transaction
    connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
    old_violations = _foreign_key_violations(connection)
    connection.commit()

    try:
        yield

        if _foreign_key_violations(connection) - old_violations:
            raise RuntimeError("The migration broke foreign key references")
    finally:
        connection.rollback()
        connection.exec_driver_sql(f"PRAGMA foreign_keys={'ON' if enabled else 'OFF'}")
        connection.commit()


def _migrate(connection) -> None:
    if connection.in_transaction():
        raise RuntimeError("Migrations need a connection without open transaction")

    with _sqlite_foreign_keys_disabled(connection):
        context.configure(
            connection=connection,
            target_metadata=Base.metadata,
            # SQLite can't alter columns, so tables have to be rebuilt
            render_as_batch=True,
        )

        with context.begin_transaction():
            context.run_migrations()


def run_migrations() -> None:
    connection = config.attributes.get("connection")

    if connection is not None:
        _migrate(connection)
        return

    params = ConnectionParameter.from_config(load_config())
    session, tunnel = interactive_connect(params=params, verify_schema=False)

    try:
        engine = session.get_bind()
        assert isinstance(engine, Engine)
        with engine.connect() as connection:
            _migrate(connection)
    finally:
        session.close()
        if tunnel is not None:
            tunnel.stop()


if context.is_offline_mode():
    raise RuntimeError("Offline mode (--sql) is not supported")

run_migrations()

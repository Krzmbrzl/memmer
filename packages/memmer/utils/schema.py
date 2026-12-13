# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""Versioning of the database schema"""

from typing import Optional

from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine

MIGRATIONS_DIRECTORY = Path(__file__).resolve().parent.parent / "migrations"


def _alembic_config() -> Config:
    config = Config()
    # % is special in the ini format
    config.set_main_option(
        "script_location", str(MIGRATIONS_DIRECTORY).replace("%", "%%")
    )
    return config


def upgrade_schema(engine: Engine, revision: str = "head") -> None:
    """Creates or upgrades the schema of the given database"""
    with engine.connect() as connection:
        config = _alembic_config()
        config.attributes["connection"] = connection
        command.upgrade(config, revision)


def downgrade_schema(engine: Engine, revision: str) -> None:
    with engine.connect() as connection:
        config = _alembic_config()
        config.attributes["connection"] = connection
        command.downgrade(config, revision)


def check_schema(engine: Engine) -> Optional[str]:
    """Returns why the database's schema can't be used, or None if it can"""
    script = ScriptDirectory.from_config(_alembic_config())

    with engine.connect() as connection:
        current = MigrationContext.configure(connection).get_current_heads()

    if current == tuple(script.get_heads()):
        return None

    known = {revision.revision for revision in script.walk_revisions()}
    if not set(current) <= known:
        return (
            "The database was upgraded by a newer version of memmer. "
            "Please update memmer."
        )

    return (
        "The database schema is outdated or missing. Back up the database, "
        "then run 'alembic upgrade head' (see the README)."
    )

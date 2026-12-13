# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import unittest

from sqlalchemy import text

from memmer.orm import Base
from memmer.utils.config import DBBackend
from memmer.utils.connection import ConnectionParameter, DBSchemaError, connect
from memmer.utils.schema import upgrade_schema

from tests.db_backends import DatabaseTestCase


class TestConnectionSQLite(DatabaseTestCase):
    def connect(self):
        assert self.url.database is not None
        backends = {backend.name.lower(): backend for backend in DBBackend}
        params = ConnectionParameter(
            db_backend=backends[self.url.get_backend_name()],
            database=self.url.database,
            address=self.url.host,
            port=self.url.port,
            user=self.url.username,
            password=self.url.password,
        )

        session, _ = connect(params)
        session.close()
        session.get_bind().engine.dispose()

    def test_current_schema_is_accepted(self):
        upgrade_schema(self.engine)

        self.connect()

    def test_empty_database_is_refused(self):
        with self.assertRaisesRegex(DBSchemaError, "alembic upgrade head"):
            self.connect()

    def test_unversioned_database_is_refused(self):
        Base.metadata.create_all(self.engine)

        with self.assertRaisesRegex(DBSchemaError, "alembic upgrade head"):
            self.connect()

    def test_outdated_database_is_refused(self):
        upgrade_schema(self.engine, "0001")

        with self.assertRaisesRegex(DBSchemaError, "alembic upgrade head"):
            self.connect()

    def test_newer_database_is_refused(self):
        upgrade_schema(self.engine)
        with self.engine.begin() as connection:
            connection.execute(text("UPDATE alembic_version SET version_num='9999'"))

        with self.assertRaisesRegex(DBSchemaError, "newer version"):
            self.connect()


class TestConnectionPostgreSQL(TestConnectionSQLite):
    backend = "postgresql"


class TestConnectionMySQL(TestConnectionSQLite):
    backend = "mysql"


if __name__ == "__main__":
    unittest.main()

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import os
import tempfile
import unittest
from decimal import Decimal
from unittest import mock

from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session as DBSession

from memmer.orm import Base, FixedCost
from memmer.utils.config import DBBackend
from memmer.utils.connection import ConnectionParameter, DBSchemaError, connect
from memmer.utils.schema import upgrade_schema

from tests.db_backends import DatabaseTestCase


class TestConnectionSQLite(DatabaseTestCase):
    def open_session(self):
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
        return session

    def connect(self):
        session = self.open_session()
        session.close()
        session.get_bind().engine.dispose()

    def test_current_schema_is_accepted(self):
        upgrade_schema(self.engine)

        self.connect()

    def test_sees_what_others_have_committed_in_between(self):
        upgrade_schema(self.engine)
        session = self.open_session()
        self.addCleanup(session.get_bind().engine.dispose)
        self.addCleanup(session.close)

        def names():
            return session.scalars(select(FixedCost.name)).all()

        # Reading doesn't end the transaction
        self.assertNotIn("new", names())

        with DBSession(self.engine) as other:
            other.add(FixedCost(name="new", cost=Decimal(1)))
            other.commit()

        self.assertIn("new", names())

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


class TestHomeDirectory(unittest.TestCase):
    def test_tilde_in_the_path_of_an_sqlite_database(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        engine = create_engine(f"sqlite:///{directory.name}/club.sqlite")
        upgrade_schema(engine)
        engine.dispose()
        params = ConnectionParameter(
            db_backend=DBBackend.SQLite, database="~/club.sqlite"
        )

        with mock.patch.dict(os.environ, {"HOME": directory.name}):
            session, _ = connect(params)

        session.close()
        session.get_bind().engine.dispose()


class TestConnectionPostgreSQL(TestConnectionSQLite):
    backend = "postgresql"


class TestConnectionMySQL(TestConnectionSQLite):
    backend = "mysql"


if __name__ == "__main__":
    unittest.main()

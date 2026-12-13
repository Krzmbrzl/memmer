# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""The database thread must stay usable after a failed operation"""

import unittest
from decimal import Decimal

from sqlalchemy import select, text

from memmer.orm import FixedCost
from memmer.utils import DatabaseThread
from memmer.utils.config import DBBackend
from memmer.utils.connection import ConnectionParameter, connect
from memmer.utils.database_thread import ChangesDiscardedError
from memmer.utils.schema import upgrade_schema
from memmer.utils.session import atomic, has_uncommitted_changes

from tests.db_backends import DatabaseTestCase


def _add(name):
    def task(session):
        with atomic(session):
            session.add(FixedCost(name=name, cost=Decimal(1)))
            session.flush()

    return task


def _names(session):
    return sorted(session.scalars(select(FixedCost.name)))


class TestRecoverySQLite(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        upgrade_schema(self.engine)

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

        self.db = DatabaseThread()
        self.addCleanup(self.db.shutdown)
        self.db.establish(lambda: connect(params)).result()
        self.addCleanup(lambda: self.db.teardown(commit=False).result())

    def run_task(self, task):
        return self.db.submit(task).result(timeout=20)

    def committed_names(self):
        with self.engine.connect() as connection:
            return sorted(connection.scalars(select(FixedCost.name)))

    def test_failed_edit_keeps_earlier_ones(self):
        self.run_task(_add("first"))

        # Names are unique
        with self.assertRaises(Exception) as caught:
            self.run_task(_add("first"))
        self.assertNotIsInstance(caught.exception, ChangesDiscardedError)

        self.run_task(_add("second"))
        self.assertTrue(self.run_task(has_uncommitted_changes))
        # Nothing got committed on the way
        self.assertNotIn("first", self.committed_names())

        self.run_task(lambda session: session.commit())
        self.assertLessEqual({"first", "second"}, set(self.committed_names()))
        self.assertFalse(self.run_task(has_uncommitted_changes))

    def test_broken_transaction_is_rolled_back_and_reported(self):
        self.run_task(_add("first"))

        def fail(session):
            session.add(FixedCost(name="first", cost=Decimal(1)))
            session.flush()

        with self.assertRaises(ChangesDiscardedError):
            self.run_task(fail)

        self.assertNotIn("first", self.run_task(_names))
        self.assertFalse(self.run_task(has_uncommitted_changes))

    def test_failed_statement_leaves_the_session_usable(self):
        with self.assertRaises(Exception):
            self.run_task(lambda session: session.execute(text("SELECT nonsense")))

        self.run_task(_add("first"))


class TestRecoveryPostgreSQL(TestRecoverySQLite):
    backend = "postgresql"


class TestRecoveryMySQL(TestRecoverySQLite):
    backend = "mysql"


if __name__ == "__main__":
    unittest.main()

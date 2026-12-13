# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""Provides empty throw-away databases on the supported backends.

SQLite always works. The others need the URL of a server on which databases may
be created and dropped, e.g. ``postgresql://user:password@localhost/postgres``
in MEMMER_TEST_POSTGRES_URL (or MySQL/MariaDB in MEMMER_TEST_MYSQL_URL). Their
tests are skipped if the variable isn't set."""

import os
import tempfile
import unittest
import uuid

import sqlalchemy
from sqlalchemy import event, make_url, text

from memmer.utils.connection import enable_foreign_key_constraint_support

_SERVER_VARIABLES = {
    "postgresql": "MEMMER_TEST_POSTGRES_URL",
    "mysql": "MEMMER_TEST_MYSQL_URL",
}


class DatabaseTestCase(unittest.TestCase):
    """Gives each test its own empty database as ``self.engine``"""

    backend = "sqlite"

    def setUp(self):
        if self.backend == "sqlite":
            directory = tempfile.TemporaryDirectory()
            self.addCleanup(directory.cleanup)
            self.url = make_url(f"sqlite:///{directory.name}/test.sqlite")
        else:
            self.url = self.__create_server_database()

        self.engine = sqlalchemy.create_engine(self.url)
        self.addCleanup(self.engine.dispose)

        if self.backend == "sqlite":
            # As memmer's connect() does
            event.listen(self.engine, "connect", enable_foreign_key_constraint_support)

    def __create_server_database(self):
        variable = _SERVER_VARIABLES[self.backend]
        if variable not in os.environ:
            self.skipTest(f"{variable} is not set")

        server_url = make_url(os.environ[variable])
        name = f"memmer_test_{uuid.uuid4().hex[:12]}"
        server = sqlalchemy.create_engine(server_url, isolation_level="AUTOCOMMIT")

        def execute(statement):
            with server.connect() as connection:
                connection.execute(text(statement))

        execute(f"CREATE DATABASE {name}")
        # Cleanups run in reverse order, so the test engine is disposed first
        self.addCleanup(server.dispose)
        self.addCleanup(execute, f"DROP DATABASE {name}")

        return server_url.set(database=name)

#!/usr/bin/env python3

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import unittest
from unittest import mock

from memmer.utils import connection
from memmer.utils.config import DBBackend


class TestTunnelCleanup(unittest.TestCase):
    """A failed connection must not leave the SSH tunnel running"""

    def connect(self, expected_error, **patches):
        tunnel = mock.MagicMock(local_bind_host="127.0.0.1", local_bind_port=1)
        params = connection.ConnectionParameter(
            db_backend=DBBackend.PostgreSQL,
            database="memmer",
            user="user",
            password="wrong",
            ssh_tunnel=mock.MagicMock(spec=connection.SSHTunnelParameter),
        )
        params.ssh_tunnel.remote_port = 5432

        patches["establish_ssh_tunnel"] = mock.MagicMock(return_value=tunnel)

        with mock.patch.multiple(connection, **patches):
            with self.assertRaises(expected_error):
                connection.connect(params)

        tunnel.stop.assert_called_once()

    def test_failed_login(self):
        # Nothing listens on the tunnel's port
        self.connect(connection.DBConnectionError)

    def test_missing_driver(self):
        self.connect(
            ModuleNotFoundError,
            create_engine=mock.MagicMock(side_effect=ModuleNotFoundError),
        )

    def test_failed_schema_check(self):
        self.connect(
            RuntimeError,
            create_engine=mock.MagicMock(),
            check_schema=mock.MagicMock(side_effect=RuntimeError),
        )


if __name__ == "__main__":
    unittest.main()

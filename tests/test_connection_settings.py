# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""Remembering the connection settings"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from memmer.utils import connection
from memmer.utils.config import (
    ConfigKey,
    DBBackend,
    MemmerConfig,
    load_config,
    save_config,
)
from memmer.utils.connection import ConnectionParameter, SSHTunnelParameter


def _restart(config: MemmerConfig) -> MemmerConfig:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "config.json"
        save_config(config, path)
        return load_config(path)


def _parameters(tunnel: bool = True, **tunnel_args) -> ConnectionParameter:
    params = ConnectionParameter(db_backend=DBBackend.PostgreSQL, database="club")
    if tunnel:
        params.ssh_tunnel = SSHTunnelParameter(
            address="example.org", user="me", **tunnel_args
        )
    return params


class TestConnectionSettings(unittest.TestCase):
    def reload(self, params, config=None) -> ConnectionParameter:
        config = ConnectionParameter.to_config(params, config)
        return ConnectionParameter.from_config(_restart(config))

    def test_ssh_tunnel_is_remembered(self):
        restored = self.reload(_parameters())

        assert restored.ssh_tunnel is not None
        self.assertEqual(restored.ssh_tunnel.address, "example.org")

    def test_regular_connection_replaces_tunnel(self):
        config = ConnectionParameter.to_config(_parameters())

        self.assertIsNone(self.reload(_parameters(tunnel=False), config).ssh_tunnel)

    def test_ssh_agent_setting_is_kept(self):
        for use_agent in (False, True):
            restored = self.reload(_parameters(use_agent=use_agent))

            assert restored.ssh_tunnel is not None
            self.assertIs(restored.ssh_tunnel.use_agent, use_agent)

    def test_booleans_stored_as_text_are_read(self):
        config = MemmerConfig()
        for text, value in (("False", False), ("True", True)):
            config[ConfigKey.SSH_USE_AGENT] = text
            self.assertIs(config.ssh_use_agent, value)

    def test_tunnel_uses_the_default_database_port(self):
        for backend, port in ((DBBackend.PostgreSQL, 5432), (DBBackend.MySQL, 3306)):
            params = _parameters()
            params.db_backend = backend
            with mock.patch.object(
                connection, "establish_ssh_tunnel", side_effect=OSError
            ) as establish:
                with self.assertRaises(connection.SSHTunnelError):
                    connection.connect(params)

            self.assertEqual(establish.call_args.args[0].remote_port, port)

    def test_no_needless_prompts_for_a_tunnel_with_agent(self):
        params = _parameters(use_agent=True)
        params.user, params.password = "me", "secret"

        with mock.patch.object(connection, "connect") as connect:
            # The base class raises on any question
            connection.interactive_connect(params, connection.InteractionProvider())

        connect.assert_called_once()


if __name__ == "__main__":
    unittest.main()

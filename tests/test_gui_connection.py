# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import unittest

from sqlalchemy import text

from tests.gui_case import GuiTestCase


class TestSavingConnectionSettings(GuiTestCase):
    def test_saved_once_connected(self):
        self.connect()

        self.assertEqual(self.saved_configs[-1].db_name, self.url.database)

    def test_saved_if_the_schema_is_outdated(self):
        # alembic needs these settings to upgrade the database
        with self.engine.begin() as connection:
            connection.execute(text("DELETE FROM alembic_version"))

        self.connect()

        self.errors.assert_called_once()
        self.assertEqual(self.saved_configs[-1].db_name, self.url.database)


if __name__ == "__main__":
    unittest.main()

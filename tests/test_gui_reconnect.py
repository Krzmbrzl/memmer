# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import shutil
import unittest

import sqlalchemy
from sqlalchemy import text

from tests.gui_case import GuiTestCase, new_member

from memmer.gui import MemberModel


class TestSwitchingDatabases(GuiTestCase):
    def populate(self, session):
        session.add(new_member("Ada"))

    def other_database(self) -> str:
        assert self.url.database is not None
        path = self.url.database + ".other"
        shutil.copy(self.url.database, path)
        engine = sqlalchemy.create_engine(f"sqlite:///{path}")
        with engine.begin() as connection:
            connection.execute(text("UPDATE members SET first_name = 'Bob'"))
        engine.dispose()
        return path

    def shown_names(self):
        """The first names listed on the overview and member-list pages"""
        self.window.main_menu.overview_button.click()
        overview = self.window.overview_page.member_table.model()
        names = [overview.index(row, 1).data() for row in range(overview.rowCount())]
        self.window.overview_page.back_button.click()

        self.window.main_menu.member_list_button.click()
        included = self.window.member_list_page.included_table.model()
        assert isinstance(included, MemberModel)
        names += [member.first_name for member in included.get_members()]
        self.window.member_list_page.back_button.click()

        return names

    def test_pages_show_the_connected_database(self):
        path = self.other_database()
        self.connect()
        self.assertEqual(self.shown_names(), ["Ada", "Ada"])

        self.window.main_menu.disconnect_button.click()
        self.wait_until(lambda: self.window.data_manager is None)
        self.connect(path)

        self.assertEqual(self.shown_names(), ["Bob", "Bob"])


if __name__ == "__main__":
    unittest.main()

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import unittest

from tests.gui_case import GuiTestCase, new_member


class TestMemberListPage(GuiTestCase):
    def populate(self, session):
        session.add_all([new_member(name) for name in ("Ada", "Bob", "Cid", "Dan")])

    def setUp(self):
        super().setUp()
        self.connect()
        self.window.main_menu.member_list_button.click()
        self.page = self.window.member_list_page

    def included(self):
        model = self.page.included_table.model()
        return sorted(member.first_name for member in model.get_members())

    def double_click(self, table, row=0):
        table.activated.emit(table.model().index(row, 0))

    def test_one_double_click_moves_one_member(self):
        # Rebuilds the tables
        self.page.selection_combo.setCurrentIndex(3)
        self.page.selection_combo.setCurrentIndex(0)

        self.double_click(self.page.included_table)

        self.assertEqual(len(self.included()), 3)


if __name__ == "__main__":
    unittest.main()

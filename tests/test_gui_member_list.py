# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import unittest

from tests.gui_case import GuiTestCase, new_member

from memmer.gui import MemberModel, SessionDialog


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
        assert isinstance(model, MemberModel)
        return sorted(member.first_name for member in model.get_members())

    def double_click(self, table, row=0):
        table.activated.emit(table.model().index(row, 0))

    def test_one_double_click_moves_one_member(self):
        # Rebuilds the tables
        self.page.selection_combo.setCurrentIndex(3)
        self.page.selection_combo.setCurrentIndex(0)

        self.double_click(self.page.included_table)

        self.assertEqual(len(self.included()), 3)

    def test_follows_changes_keeping_manual_ones(self):
        self.double_click(self.page.included_table)
        removed = {"Ada", "Bob", "Cid", "Dan"} - set(self.included())

        dialog = SessionDialog(parent=self.window)
        dialog.name_edit.setText("Dance")
        dialog.save_button.click()
        self.settle()
        self.data.members.append(new_member("Eve", id=99))
        self.window.member_created.emit(self.data.members[-1])

        combo = self.page.selection_combo
        self.assertIn(
            "Participants: Dance", [combo.itemText(i) for i in range(combo.count())]
        )
        self.assertEqual(
            self.included(), sorted({"Ada", "Bob", "Cid", "Dan", "Eve"} - removed)
        )


if __name__ == "__main__":
    unittest.main()

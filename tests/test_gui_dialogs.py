# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import unittest

from PySide6.QtCore import QDate
from sqlalchemy import select

from memmer.gui import MemberDialog, SessionDialog
from memmer.orm import Member, Session

from tests.gui_case import GuiTestCase, new_member


def _fill(dialog: MemberDialog):
    dialog.gender_combo.setCurrentIndex(0)
    dialog.first_name_edit.setText("Grace")
    dialog.last_name_edit.setText("Hopper")
    dialog.birthday_edit.setDate(QDate(1990, 1, 1))
    dialog.street_edit.setText("Street")
    dialog.street_number_edit.setText("1")
    dialog.postal_code_edit.setText("01067")
    dialog.city_edit.setText("Dresden")


class TestDialogs(GuiTestCase):
    def populate(self, session):
        session.add(new_member("Ada"))

    def setUp(self):
        super().setUp()
        self.connect()

    def open_from_menu(self, action, dialog_type):
        action.trigger()
        dialog = self.window.findChild(dialog_type)
        assert dialog is not None
        return dialog

    def test_editing_blocks_the_main_window(self):
        # So that nothing gets saved while e.g. a tally is pending
        for action, dialog_type in (
            (self.window.new_member_action, MemberDialog),
            (self.window.new_session_action, SessionDialog),
        ):
            dialog = self.open_from_menu(action, dialog_type)
            self.assertTrue(dialog.isModal())
            dialog.reject()

        self.window.main_menu.overview_button.click()
        table = self.window.overview_page.member_table
        table.activated.emit(table.model().index(0, 0))
        dialog = self.window.overview_page.findChild(MemberDialog)
        assert dialog is not None
        self.assertTrue(dialog.isModal())

    def test_creating_twice_creates_one_member(self):
        dialog = MemberDialog(parent=self.window)
        _fill(dialog)

        dialog.save_button.click()
        dialog.save_button.click()
        self.settle()

        names = self.query(select(Member.first_name))
        self.assertEqual(sorted(row[0] for row in names), ["Ada", "Grace"])

    def test_creating_twice_creates_one_session(self):
        dialog = SessionDialog(parent=self.window)
        dialog.name_edit.setText("Dance")

        dialog.save_button.click()
        dialog.save_button.click()
        self.settle()

        self.assertEqual(len(self.query(select(Session.name))), 1)
        self.errors.assert_not_called()

    def test_honorary_members_pay_no_base_fee(self):
        member = self.data.members[0]
        dialog = MemberDialog(member=member, parent=self.window)
        self.settle()
        self.assertEqual(dialog.monthly_fee_edit.value(), 5)

        dialog.honorary_member_checkbox.setChecked(True)
        self.settle()

        self.assertEqual(dialog.monthly_fee_edit.value(), 0)


if __name__ == "__main__":
    unittest.main()

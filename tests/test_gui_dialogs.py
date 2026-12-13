# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import unittest

from PySide6.QtCore import QDate, Qt
from sqlalchemy import select

from memmer.gui import MemberDialog, SessionDialog
from memmer.orm import DiscountRule, Member, MemberDiscount, Session
from memmer.queries import Rule, parse_percentages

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
        student = Rule("Student", parse_percentages("50"), assigned_only=True)
        session.add(student.to_row())
        honorary = Rule(
            "Honorary",
            parse_percentages("0"),
            group_name="Honorary",
            fixed_sessions=False,
            hourly_sessions=False,
            honorary=True,
        )
        session.add(honorary.to_row())

    def setUp(self):
        super().setUp()
        self.connect()

    def open_from_menu(self, action, dialog_type):
        action.trigger()
        dialog = self.window.findChild(dialog_type)
        assert dialog is not None
        return dialog

    def editors(self, dialog_type):
        return [d for d in self.window.findChildren(dialog_type) if d.isVisible()]

    def activate(self, table, row=0):
        table.activated.emit(table.model().index(row, 0))

    def test_several_dialogs_but_one_per_member(self):
        self.window.new_member_action.trigger()
        self.window.main_menu.overview_button.click()
        table = self.window.overview_page.member_table

        self.activate(table)
        self.activate(table)

        dialogs = self.editors(MemberDialog)
        self.assertEqual(len(dialogs), 2)
        self.assertFalse(any(dialog.isModal() for dialog in dialogs))

    def test_one_dialog_per_session(self):
        dialog = SessionDialog(parent=self.window)
        dialog.name_edit.setText("Dance")
        dialog.save_button.click()
        self.settle()
        self.window.main_menu.overview_button.click()

        self.activate(self.window.overview_page.session_table)
        self.activate(self.window.overview_page.session_table)

        self.assertEqual(len(self.editors(SessionDialog)), 1)

    def test_disconnecting_closes_the_dialogs(self):
        # They would otherwise save into the next database
        self.window.new_member_action.trigger()
        self.window.new_session_action.trigger()

        self.window.main_menu.disconnect_button.click()
        self.wait_until(lambda: self.window.data_manager is None)

        self.assertEqual(self.editors(MemberDialog), [])
        self.assertEqual(self.editors(SessionDialog), [])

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

    def test_assigned_discounts(self):
        member = self.data.members[0]
        dialog = MemberDialog(member=member, parent=self.window)
        self.settle()
        item = dialog.discounts_list.item(0)
        self.assertEqual(item.text(), "Student")

        item.setCheckState(Qt.CheckState.Checked)
        self.settle()
        self.assertEqual(dialog.monthly_fee_edit.value(), 2.5)

        dialog.save_button.click()
        self.settle()
        self.assertEqual(len(self.query(select(MemberDiscount.rule_id))), 1)

        dialog = MemberDialog(member=member, parent=self.window)
        self.settle()
        item = dialog.discounts_list.item(0)
        self.assertEqual(item.checkState(), Qt.CheckState.Checked)

        item.setCheckState(Qt.CheckState.Unchecked)
        dialog.save_button.click()
        self.settle()
        self.assertEqual(self.query(select(MemberDiscount.rule_id)), [])

    def test_new_member_with_discount(self):
        dialog = MemberDialog(parent=self.window)
        _fill(dialog)
        dialog.discounts_list.item(0).setCheckState(Qt.CheckState.Checked)

        dialog.save_button.click()
        self.settle()

        self.assertEqual(len(self.query(select(MemberDiscount.rule_id))), 1)
        self.errors.assert_not_called()


if __name__ == "__main__":
    unittest.main()

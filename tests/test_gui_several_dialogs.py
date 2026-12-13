# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""Dialogs that are open side by side must not damage each other's changes"""

import unittest
from decimal import Decimal

from PySide6.QtCore import Qt
from sqlalchemy import select

from memmer.gui import MemberDialog, SessionDialog
from memmer.orm import Member, Session
from memmer.queries import get_relatives

from tests.gui_case import GuiTestCase, new_member


def _pick(table, first_name: str):
    """Double-clicks the row of the member with the given first name"""
    model = table.model()
    for row in range(model.rowCount()):
        if model.index(row, 1).data() == first_name:
            table.activated.emit(model.index(row, 0))
            return
    raise AssertionError(f"{first_name} isn't listed")


def _tick(dialog: MemberDialog, session_name: str):
    model = dialog.sessions_table.model()
    for row in range(model.rowCount()):
        if model.index(row, 0).data() == session_name:
            model.setData(
                model.index(row, 0),
                Qt.CheckState.Checked.value,
                Qt.ItemDataRole.CheckStateRole,
            )
            return
    raise AssertionError(f"{session_name} isn't listed")


class TestSeveralDialogs(GuiTestCase):
    def populate(self, session):
        ada, bob, cid = (new_member(name) for name in ("Ada", "Bob", "Cid"))
        session.add_all([ada, bob, cid])
        session.add_all(
            [
                Session(name="Dance", membership_fee=Decimal(10), members=[cid]),
                Session(name="Yoga", membership_fee=Decimal(10)),
            ]
        )

    def setUp(self):
        super().setUp()
        self.connect()

    def member_dialog(self, name: str) -> MemberDialog:
        member = next(m for m in self.data.members if m.first_name == name)
        return MemberDialog(member=member, parent=self.window)

    def session_dialog(self, name: str) -> SessionDialog:
        session = next(s for s in self.data.sessions if s.name == name)
        return SessionDialog(session=session, parent=self.window)

    def save(self, dialog):
        dialog.save_button.click()
        self.settle()
        self.errors.assert_not_called()

    def participants(self, name: str):
        statement = select(Member.first_name).join(Member.participating_sessions)
        return sorted(
            row[0] for row in self.query(statement.where(Session.name == name))
        )

    def test_deleting_a_member_elsewhere(self):
        dance = self.session_dialog("Dance")

        self.member_dialog("Ada").delete_button.click()
        self.settle()
        _pick(dance.remaining_member_table, "Bob")
        self.save(dance)

        self.assertEqual(self.participants("Dance"), ["Bob", "Cid"])

    def test_picking_a_member_that_was_deleted(self):
        dance = self.session_dialog("Dance")
        _pick(dance.remaining_member_table, "Ada")

        self.member_dialog("Ada").delete_button.click()
        self.settle()
        self.save(dance)

        self.assertEqual(self.participants("Dance"), ["Cid"])

    def test_deleting_a_session_elsewhere(self):
        bob = self.member_dialog("Bob")
        _tick(bob, "Dance")
        _tick(bob, "Yoga")

        self.session_dialog("Dance").delete_button.click()
        self.settle()
        self.save(bob)

        self.assertEqual(self.participants("Yoga"), ["Bob"])

    def test_session_dialog_keeps_participants_added_elsewhere(self):
        dance = self.session_dialog("Dance")
        bob = self.member_dialog("Bob")

        _tick(bob, "Dance")
        self.save(bob)
        _pick(dance.remaining_member_table, "Ada")
        self.save(dance)

        self.assertEqual(self.participants("Dance"), ["Ada", "Bob", "Cid"])

    def test_member_dialog_keeps_sessions_added_elsewhere(self):
        bob = self.member_dialog("Bob")
        dance = self.session_dialog("Dance")

        _pick(dance.remaining_member_table, "Bob")
        self.save(dance)
        _tick(bob, "Yoga")
        self.save(bob)

        self.assertEqual(self.participants("Dance"), ["Bob", "Cid"])
        self.assertEqual(self.participants("Yoga"), ["Bob"])

    def test_member_dialog_keeps_relatives_added_elsewhere(self):
        ada = self.member_dialog("Ada")
        bob = self.member_dialog("Bob")

        _pick(ada.potential_relatives_table, "Bob")
        self.save(ada)
        _pick(bob.potential_relatives_table, "Cid")
        self.save(bob)

        def relatives_of_bob(session):
            member = session.scalars(select(Member).filter_by(first_name="Bob")).one()
            return sorted(m.first_name for m in get_relatives(session, member))

        self.assertEqual(
            self.window.db_controller.run_sync(relatives_of_bob), ["Ada", "Cid"]
        )


if __name__ == "__main__":
    unittest.main()

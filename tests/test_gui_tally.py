# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime
import os
import sys
import tempfile
import threading
import unittest
from decimal import Decimal

from PySide6.QtWidgets import QApplication
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from memmer.gui import MemberDialog, OneTimeFeeModel
from memmer.orm import OneTimeFee, Setting

from tests.gui_case import GuiTestCase, new_member


class TestTally(GuiTestCase):
    def populate(self, session):
        member = new_member(
            "Ada",
            iban="DE02700100800030876808",
            bic="PBNKDEFF",
            account_owner="Ada Test",
            sepa_mandate_date=datetime.date(2020, 1, 1),
        )
        member.one_time_fees = [OneTimeFee(reason="Admission", amount=Decimal(15))]
        session.add(member)
        session.add_all(
            Setting(name=name, value=value)
            for name, value in (
                (Setting.TALLY_E2E_ID_TEMPLATE, "M{mem_id}"),
                (Setting.TALLY_PURPOSE, "Fee"),
                (Setting.TALLY_CREDITOR_NAME, "Club"),
                (Setting.TALLY_CREDITOR_IBAN, "DE02700100800030876808"),
                (Setting.TALLY_CREDITOR_BIC, "PBNKDEFF"),
                (Setting.TALLY_CREDITOR_ID, "DE98ZZZ09999999999"),
            )
        )

    def create_tally(self, keep: bool):
        dialog = self.patch(sys.modules["memmer.gui.TallyWidget"], "TallyResultDialog")
        dialog.return_value.decision = "keep" if keep else "discard"
        # While the tally is pending, nothing else can be opened
        blocked = []
        dialog.return_value.exec.side_effect = lambda: blocked.append(
            not self.window.menu_new.isEnabled()
            and not self.window.tally_page.back_button.isEnabled()
        )
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.window.main_menu.tally_button.click()
        page = self.window.tally_page
        page.out_dir_input.path = directory.name
        page.create_button.click()
        self.wait_until(lambda: page.create_button.isEnabled())
        self.settle()
        dialog.assert_called_once()
        self.assertEqual(blocked, [True])

    def test_no_tally_while_a_member_is_being_edited(self):
        self.connect()
        self.window.new_member_action.trigger()

        self.window.main_menu.tally_button.click()
        page = self.window.tally_page
        with tempfile.TemporaryDirectory() as directory:
            page.out_dir_input.path = directory
            page.create_button.click()
            self.settle()

            self.warnings.assert_called_once()
            self.assertEqual(os.listdir(directory), [])

    def billed_fees_after(self, keep: bool):
        self.connect()
        member = self.data.members[0]

        self.create_tally(keep)

        # Adding a fee writes the member's whole list back
        dialog = MemberDialog(member=member, parent=self.window)
        fees = dialog.one_time_fees_table.model()
        assert isinstance(fees, OneTimeFeeModel)
        fees.add_fee("Shirt", Decimal(5))
        dialog.save_button.click()
        self.settle()

        return sorted(row[0] for row in self.query(select(OneTimeFee.reason)))

    def test_billed_fees_are_not_saved_again(self):
        self.assertEqual(self.billed_fees_after(keep=True), ["Shirt"])

    def test_discarded_tally_keeps_the_fees(self):
        self.assertEqual(self.billed_fees_after(keep=False), ["Admission", "Shirt"])

    def test_tally_that_cannot_be_saved_leaves_nothing_behind(self):
        self.connect()
        dialog = self.patch(sys.modules["memmer.gui.TallyWidget"], "TallyResultDialog")
        dialog.return_value.decision = "keep"
        self.patch(DBSession, "commit", side_effect=RuntimeError("Connection lost"))
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.window.main_menu.tally_button.click()
        page = self.window.tally_page
        page.out_dir_input.path = directory.name
        page.create_button.click()
        self.wait_until(lambda: self.errors.called)
        self.wait_until(lambda: page.create_button.isEnabled())
        self.settle()

        # Nothing that could be sent to the bank
        self.assertEqual(
            [name for name in os.listdir(directory.name) if name.endswith(".xml")], []
        )
        # ... and nothing left that a later commit would save
        fees = self.query(select(OneTimeFee.reason))
        self.assertEqual([row[0] for row in fees], ["Admission"])

    def test_window_stays_open_while_a_tally_is_created(self):
        self.connect()
        widget = sys.modules["memmer.gui.TallyWidget"]
        dialog = self.patch(widget, "TallyResultDialog")
        dialog.return_value.decision = "discard"
        finish = threading.Event()
        self.addCleanup(finish.set)
        create_tally = widget.create_tally

        def slow_tally(*args, **kwargs):
            finish.wait(10)
            return create_tally(*args, **kwargs)

        self.patch(widget, "create_tally", side_effect=slow_tally)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        # Else a window that does close leaves the cleanup waiting forever
        self.patch(self.window.db_controller, "shutdown")

        self.window.show()
        self.window.main_menu.tally_button.click()
        page = self.window.tally_page
        page.out_dir_input.path = directory.name
        page.create_button.click()

        closed = self.window.close()
        finish.set()
        self.wait_until(lambda: page.create_button.isEnabled())
        self.settle()

        self.assertFalse(closed)
        self.assertTrue(self.window.isVisible())
        # No question about a tally that hasn't been reviewed
        self.questions.assert_not_called()
        self.assertEqual(os.listdir(directory.name), [])

    def test_closing_twice_waits_for_the_commit(self):
        self.connect()
        dialog = MemberDialog(member=self.data.members[0], parent=self.window)
        dialog.phone_number_edit.setText("0351 123456")
        dialog.save_button.click()
        self.settle()

        finish = threading.Event()
        self.addCleanup(finish.set)
        commit = DBSession.commit

        def slow_commit(session):
            finish.wait(10)
            commit(session)

        self.patch(DBSession, "commit", autospec=True, side_effect=slow_commit)
        # Else a window that does close leaves the cleanup waiting forever
        self.patch(self.window.db_controller, "shutdown")
        quit_application = self.patch(QApplication, "quit")

        self.window.show()
        self.window.close()
        # The question whether to commit has been answered, the commit runs
        self.wait_until(lambda: self.questions.called)
        closed_again = self.window.close()
        finish.set()
        self.wait_until(lambda: quit_application.called)

        self.assertFalse(closed_again)
        quit_application.assert_called_once()


if __name__ == "__main__":
    unittest.main()

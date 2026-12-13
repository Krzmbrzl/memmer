# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime
import sys
import tempfile
import unittest
from decimal import Decimal

from sqlalchemy import select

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
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.window.main_menu.tally_button.click()
        page = self.window.tally_page
        page.out_dir_input.path = directory.name
        page.create_button.click()
        self.wait_until(lambda: page.create_button.isEnabled())
        self.settle()
        dialog.assert_called_once()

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


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import unittest
from decimal import Decimal

from PySide6.QtWidgets import QDoubleSpinBox, QStyleOptionViewItem
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from memmer import AdmissionFeeKey
from memmer.gui import MemberDialog, OneTimeFeeModel
from memmer.orm import FixedCost, Member, OneTimeFee

from tests.gui_case import GuiTestCase, new_member


class TestOneTimeFeesArePositive(GuiTestCase):
    def populate(self, session):
        member = new_member("Ada")
        member.one_time_fees = [OneTimeFee(reason="Credit", amount=Decimal(-5))]
        session.add(member)
        session.add(FixedCost(name=AdmissionFeeKey, cost=Decimal(0)))

    def setUp(self):
        super().setUp()
        self.connect()

    def fees(self, dialog: MemberDialog) -> OneTimeFeeModel:
        model = dialog.one_time_fees_table.model()
        assert isinstance(model, OneTimeFeeModel)
        return model

    def test_negative_amounts_cannot_be_entered(self):
        dialog = MemberDialog(member=self.data.members[0], parent=self.window)
        model = self.fees(dialog)
        index = model.index(0, OneTimeFeeModel.Column.Amount)

        delegate = dialog.one_time_fees_table.itemDelegateForColumn(1)
        editor = delegate.createEditor(dialog, QStyleOptionViewItem(), index)
        assert isinstance(editor, QDoubleSpinBox)
        self.assertEqual(editor.minimum(), 0)

        self.assertFalse(model.setData(index, "-1"))
        new = model.index(model.rowCount() - 1, OneTimeFeeModel.Column.Amount)
        self.assertFalse(model.setData(new, "-1"))

    def test_stored_credit_has_to_be_removed(self):
        dialog = MemberDialog(member=self.data.members[0], parent=self.window)

        self.assertFalse(dialog.validator.validate())

        self.fees(dialog).setData(
            self.fees(dialog).index(0, OneTimeFeeModel.Column.Amount), "5"
        )
        self.assertTrue(dialog.validator.validate())

    def test_admission_fee_of_zero_is_not_charged(self):
        dialog = MemberDialog(parent=self.window)

        self.assertEqual(self.fees(dialog).get_fees(), [])


class TestSavingKeepsOthersChanges(GuiTestCase):
    """Someone else changes the database while the data is shown here"""

    def populate(self, session):
        member = new_member("Ada")
        member.one_time_fees = [OneTimeFee(reason="Admission", amount=Decimal(15))]
        session.add(member)

    def setUp(self):
        super().setUp()
        self.connect()
        self.dialog = MemberDialog(member=self.data.members[0], parent=self.window)

        with DBSession(self.engine) as session:
            member = session.scalars(select(Member)).one()
            # E.g. a tally that billed the admission fee
            session.delete(member.one_time_fees[0])
            member.city = "Leipzig"
            session.commit()

    def add_fee(self):
        model = self.dialog.one_time_fees_table.model()
        assert isinstance(model, OneTimeFeeModel)
        model.add_fee("Shirt", Decimal(5))

    def save(self):
        self.dialog.save_button.click()
        self.settle()
        self.errors.assert_not_called()

    def test_billed_fees_stay_gone(self):
        self.add_fee()
        self.save()

        fees = self.query(select(OneTimeFee.reason))
        self.assertEqual([row[0] for row in fees], ["Shirt"])
        member = self.data.members[0]
        self.assertEqual([f.reason for f in member.one_time_fees], ["Shirt"])

    def test_untouched_fields_keep_others_values(self):
        self.dialog.phone_number_edit.setText("0351 123456")
        self.save()

        stored = self.query(select(Member.city, Member.phone_number))
        self.assertEqual([tuple(row) for row in stored], [("Leipzig", "0351 123456")])
        self.assertEqual(self.data.members[0].city, "Leipzig")


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import unittest
from decimal import Decimal

from PySide6.QtWidgets import QDoubleSpinBox, QStyleOptionViewItem

from memmer import AdmissionFeeKey
from memmer.gui import MemberDialog, OneTimeFeeModel
from memmer.orm import FixedCost, OneTimeFee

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


if __name__ == "__main__":
    unittest.main()

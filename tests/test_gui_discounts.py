#!/usr/bin/env python3

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime
import unittest
from dataclasses import replace

from sqlalchemy import select

from memmer.gui import DiscountRuleDialog, DiscountRulesDialog
from memmer.orm import DiscountRule, MemberDiscount, RankBy
from memmer.queries import Rule, legacy_discount_rules, parse_percentages

from tests.gui_case import GuiTestCase, new_member


def _student() -> Rule:
    return Rule("Student", parse_percentages("50"), assigned_only=True)


class TestDiscountDialogs(GuiTestCase):
    def populate(self, session):
        member = new_member(
            "Ada",
            sepa_mandate_date=datetime.date(2020, 1, 1),
            iban="DE02700100800030876808",
            bic="PBNKDEFF",
            account_owner="Ada",
        )
        rule = _student().to_row()
        session.add_all([member, rule])
        session.flush()
        session.add(MemberDiscount(member_id=member.id, rule_id=rule.id))

    def setUp(self):
        super().setUp()
        self.connect()
        self.window.main_menu.discounts_button.click()
        dialog = self.window.findChild(DiscountRulesDialog)
        assert dialog is not None
        self.dialog = dialog

    def names(self):
        return sorted(row[0] for row in self.query(select(DiscountRule.name)))

    def select(self, name: str):
        tree = self.dialog.rules_tree
        for row in range(tree.topLevelItemCount()):
            item = tree.topLevelItem(row)
            if item.text(0) == name:
                tree.setCurrentItem(item)
                return
        self.fail("No rule " + name)

    def editor(self) -> DiscountRuleDialog:
        editors = [
            d for d in self.dialog.findChildren(DiscountRuleDialog) if d.isVisible()
        ]
        self.assertEqual(len(editors), 1)
        return editors[0]

    def save(self):
        self.dialog.save_button.click()
        self.settle()
        self.errors.assert_not_called()

    def test_editor_keeps_all_values(self):
        for row in legacy_discount_rules():
            rule = Rule.from_row(row)
            editor = DiscountRuleDialog(rule, [], [], parent=self.dialog)
            result = editor.rule()

            # Parts that the ranking can't reduce are dropped
            self.assertEqual(result, rule)

    def test_add_rule(self):
        self.dialog.add_button.click()
        editor = self.editor()
        editor.name_edit.setText("Seniors")
        editor.percentages_edit.setText("80")
        editor.min_age_spin.setValue(65)
        editor.ok_button.click()

        # Nothing is stored before saving
        self.assertNotIn("Seniors", self.names())
        self.save()

        self.assertIn("Seniors", self.names())
        self.assertEqual(
            self.query(
                select(DiscountRule.min_age, DiscountRule.group_name).where(
                    DiscountRule.name == "Seniors"
                )
            ),
            [(65, "General")],
        )

    def test_decimal_comma(self):
        self.dialog.add_button.click()
        editor = self.editor()
        editor.name_edit.setText("Odd")

        for text, expected in (
            ("87,5", "87.5"),
            ("100; 87,5 %; 0", "100,87.5,0"),
            ("12.5;50", "12.5,50"),
        ):
            editor.percentages_edit.setText(text)
            self.assertEqual(editor.rule().percentages, parse_percentages(expected))

        # Commas don't separate percentages
        editor.percentages_edit.setText("100, 75, 0")
        editor.ok_button.click()
        self.assertTrue(editor.isVisible())

    def test_invalid_input_is_refused(self):
        self.dialog.add_button.click()
        editor = self.editor()
        editor.name_edit.setText("student")
        editor.percentages_edit.setText("120")

        editor.ok_button.click()

        self.assertTrue(editor.isVisible())
        self.assertEqual(sum(c.issue is not None for c in editor.validator.checks), 2)

    def test_ranking_by_hours_only_reduces_hourly_sessions(self):
        self.dialog.add_button.click()
        editor = self.editor()

        editor.rank_combo.setCurrentIndex(RankBy.Hours.value)

        rule = editor.rule()
        self.assertEqual(
            (rule.base_fee, rule.fixed_sessions, rule.hourly_sessions),
            (False, False, True),
        )
        self.assertFalse(editor.base_fee_checkbox.isEnabled())

    def test_edit_keeps_assignments(self):
        self.select("Student")
        self.dialog.edit_button.click()
        editor = self.editor()
        editor.name_edit.setText("Pupil")
        editor.ok_button.click()
        self.save()

        self.assertIn("Pupil", self.names())
        self.assertNotIn("Student", self.names())
        self.assertEqual(len(self.query(select(MemberDiscount.rule_id))), 1)

    def test_swapping_names(self):
        self.select("Student")
        self.dialog.duplicate_button.click()
        self.save()
        rules = self.window.db_controller.run_sync(
            lambda session: [
                Rule.from_row(row) for row in session.scalars(select(DiscountRule))
            ]
        )
        first, second = [r for r in rules if r.name.startswith("Student")]

        dialog = DiscountRulesDialog(parent=self.window)
        draft = dialog.draft()
        dialog._DiscountRulesDialog__draft = [
            replace(r, name=second.name)
            if r.id == first.id
            else replace(r, name=first.name)
            if r.id == second.id
            else r
            for r in draft
        ]
        dialog.save_button.click()
        self.settle()

        self.errors.assert_not_called()
        names = dict(self.query(select(DiscountRule.id, DiscountRule.name)))
        self.assertEqual((names[first.id], names[second.id]), (second.name, first.name))

    def test_delete_asks_if_assigned(self):
        self.select("Student")
        self.dialog.remove_button.click()
        self.save()

        self.questions.assert_called_once()
        self.assertNotIn("Student", self.names())
        self.assertEqual(self.query(select(MemberDiscount.rule_id)), [])

    def test_preview_follows_the_draft(self):
        self.settle()
        self.assertEqual(self.dialog.changes_tree.topLevelItemCount(), 0)
        self.dialog.show_discounted_checkbox.setChecked(True)
        self.assertEqual(self.dialog.changes_tree.topLevelItemCount(), 1)
        self.assertIn("2.50€ (50.0%)", self.dialog.summary_label.text())
        self.dialog.show_discounted_checkbox.setChecked(False)

        self.select("Student")
        self.dialog.remove_button.click()
        self.settle()

        tree = self.dialog.changes_tree
        self.assertEqual(tree.topLevelItemCount(), 1)
        item = tree.topLevelItem(0)
        self.assertEqual(
            [item.text(column) for column in range(6)],
            ["Test, Ada", "5.00€", "2.50€", "5.00€", "+2.50€", "Student"],
        )
        self.assertIn("1 pay more", self.dialog.summary_label.text())

    def test_cancel_discards(self):
        before = self.names()
        self.select("Student")
        self.dialog.remove_button.click()

        self.dialog.cancel_button.click()
        self.settle()

        self.assertEqual(self.names(), before)


if __name__ == "__main__":
    unittest.main()

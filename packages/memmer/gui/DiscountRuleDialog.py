# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from .compiled_ui_files.ui_DiscountRuleDialog import Ui_DiscountRuleDialog

from typing import Optional, Sequence, Tuple

from dataclasses import replace
from decimal import Decimal

from PySide6.QtWidgets import QComboBox, QSpinBox

from memmer.gui import MemmerDialog, FormValidator, Issue, error
from memmer.orm import RankBy
from memmer.queries import Rule, parse_percentages, format_percentages
from memmer.queries.discounts import DEFAULT_GROUP

# The entries of the trainer/honorary combo boxes
_TRISTATE = (None, True, False)


class DiscountRuleDialog(MemmerDialog, Ui_DiscountRuleDialog):
    """Edits a single discount rule. Nothing gets stored; after accepting, the
    result is available from rule()."""

    def __init__(
        self,
        rule: Rule,
        other_names: Sequence[str],
        groups: Sequence[str],
        parent=None,
    ):
        super().__init__(parent)

        self.setupUi(self)

        self.__rule = rule
        self.__other_names = {name.casefold() for name in other_names}

        self.__connect_signals()

        self.__init_state(groups)

        self.__setup_validation()

    def __connect_signals(self):
        self.cancel_button.clicked.connect(self.reject)
        self.ok_button.clicked.connect(self.__ok_triggered)
        self.rank_combo.currentIndexChanged.connect(self.__ranking_changed)

    def __optional_spins(self) -> Tuple[Tuple[QSpinBox, str], ...]:
        return (
            (self.min_age_spin, "min_age"),
            (self.max_age_spin, "max_age"),
            (self.membership_years_spin, "min_membership_years"),
            (self.min_children_spin, "min_children"),
            (self.min_adults_spin, "min_adults"),
            (self.max_adults_spin, "max_adults"),
            (self.ranked_adults_spin, "ranked_adults"),
        )

    def __tristate_combos(self) -> Tuple[Tuple[QComboBox, str], ...]:
        return ((self.trainer_combo, "trainer"), (self.honorary_combo, "honorary"))

    def __init_state(self, groups: Sequence[str]):
        rule = self.__rule

        self.name_edit.setText(rule.name)
        self.group_combo.addItems(sorted({*groups, DEFAULT_GROUP}))
        self.group_combo.setCurrentText(rule.group_name)

        self.base_fee_checkbox.setChecked(rule.base_fee)
        self.fixed_sessions_checkbox.setChecked(rule.fixed_sessions)
        self.hourly_sessions_checkbox.setChecked(rule.hourly_sessions)
        self.assigned_checkbox.setChecked(rule.assigned_only)

        self.percentages_edit.setText(
            format_percentages(rule.percentages).replace(",", ", ")
        )

        for spin, name in self.__optional_spins():
            value = getattr(rule, name)
            spin.setValue(-1 if value is None else value)
        for combo, name in self.__tristate_combos():
            combo.setCurrentIndex(_TRISTATE.index(getattr(rule, name)))

        self.rank_combo.setCurrentIndex(rule.rank_by.value)
        self.__ranking_changed()

    def __ranking(self) -> RankBy:
        return RankBy(self.rank_combo.currentIndex())

    def __ranking_changed(self):
        ranking = self.__ranking()

        usable = (
            (self.base_fee_checkbox, ranking not in (RankBy.Sessions, RankBy.Hours)),
            (self.fixed_sessions_checkbox, ranking != RankBy.Hours),
        )
        for checkbox, enabled in usable:
            checkbox.setEnabled(enabled)
            if not enabled:
                checkbox.setChecked(False)

        self.family_group.setVisible(ranking == RankBy.Family)

        hints = {
            RankBy.Nothing: self.tr("For example 80 for a discount of 20%."),
            RankBy.Sessions: self.tr(
                "By session, most expensive first; the last one repeats. "
                "For example 100, 75, 0."
            ),
            RankBy.Hours: self.tr(
                "By weekly hour of the sessions charged by the hour; the last one "
                "repeats. For example 100, 100, 50."
            ),
            RankBy.Family: self.tr(
                "By family member, highest fee first; the last one repeats. "
                "For example 100, 50."
            ),
        }
        self.percentages_hint_label.setText(hints[ranking])

    def __setup_validation(self):
        self.validator = FormValidator(self, self.ok_button)
        self.validator.add_check(self.__check_name, [self.name_edit])
        self.validator.add_check(self.__check_percentages, [self.percentages_edit])
        self.validator.add_check(
            self.__check_applies_to,
            [
                self.base_fee_checkbox,
                self.fixed_sessions_checkbox,
                self.hourly_sessions_checkbox,
            ],
        )

    def __check_name(self) -> Optional[Issue]:
        name = self.name_edit.text().strip()

        if not name:
            return error(self.tr("Please enter a name"))
        if name.casefold() in self.__other_names:
            return error(self.tr("There is already a rule with this name"))
        return None

    def __percentages(self) -> Tuple[Decimal, ...]:
        return parse_percentages(self.percentages_edit.text())

    def __check_percentages(self) -> Optional[Issue]:
        try:
            values = self.__percentages()
        except ValueError:
            return error(
                self.tr("Please enter percentages from 0 to 100, separated by commas")
            )
        # The database's limit
        if len(format_percentages(values)) > 255:
            return error(self.tr("Too many percentages"))
        return None

    def __check_applies_to(self) -> Optional[Issue]:
        if not any(
            checkbox.isChecked()
            for checkbox in (
                self.base_fee_checkbox,
                self.fixed_sessions_checkbox,
                self.hourly_sessions_checkbox,
            )
        ):
            return error(self.tr("Please select what the discount applies to"))
        return None

    def __ok_triggered(self):
        if self.validator.validate():
            self.accept()

    def rule(self) -> Rule:
        values = {}
        for spin, name in self.__optional_spins():
            values[name] = None if spin.value() < 0 else spin.value()
        for combo, name in self.__tristate_combos():
            values[name] = _TRISTATE[combo.currentIndex()]

        # Keep the family settings out of rules that don't use them
        if self.__ranking() != RankBy.Family:
            for name in ("min_children", "min_adults", "max_adults", "ranked_adults"):
                values[name] = None

        return replace(
            self.__rule,
            name=self.name_edit.text().strip(),
            group_name=self.group_combo.currentText().strip() or DEFAULT_GROUP,
            rank_by=self.__ranking(),
            percentages=self.__percentages(),
            base_fee=self.base_fee_checkbox.isChecked(),
            fixed_sessions=self.fixed_sessions_checkbox.isChecked(),
            hourly_sessions=self.hourly_sessions_checkbox.isChecked(),
            assigned_only=self.assigned_checkbox.isChecked(),
            **values,
        )

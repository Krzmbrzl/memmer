# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from .compiled_ui_files.ui_DiscountRulesDialog import Ui_DiscountRulesDialog

from typing import Callable, List, Optional

import datetime
from dataclasses import replace
from decimal import Decimal

from PySide6.QtCore import Qt, QDate
from PySide6.QtWidgets import QHeaderView, QMessageBox, QTreeWidgetItem
from sqlalchemy import func, select

from memmer.gui import MemmerDialog, DiscountRuleDialog
from memmer.orm import MemberDiscount, RankBy
from memmer.queries import (
    FeePreview,
    Rule,
    load_rules,
    preview_rule_changes,
    save_rules,
)
from memmer.utils import atomic
from memmer.utils.time import (
    collection_date_for,
    min_collection_date,
    suggested_collection_month,
)


class DiscountRulesDialog(MemmerDialog, Ui_DiscountRulesDialog):
    """Edits the club's discount rules. Changes are only stored on saving."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setupUi(self)

        self.__connect_signals()

        self.__init_state()

    def __connect_signals(self):
        self.add_button.clicked.connect(self.__add_triggered)
        self.edit_button.clicked.connect(self.__edit_triggered)
        self.duplicate_button.clicked.connect(self.__duplicate_triggered)
        self.remove_button.clicked.connect(self.__remove_triggered)
        self.cancel_button.clicked.connect(self.reject)
        self.save_button.clicked.connect(self.__save_triggered)
        self.rules_tree.itemActivated.connect(lambda *_: self.__edit_triggered())
        self.rules_tree.itemSelectionChanged.connect(self.__selection_changed)
        self.date_edit.dateChanged.connect(lambda _: self.__update_preview())
        self.show_discounted_checkbox.toggled.connect(lambda _: self.__show_members())

    def __init_state(self):
        def load(sql_session):
            assert sql_session is not None
            return load_rules(sql_session)

        self.__stored: List[Rule] = self.db().run_sync(load)
        self.__draft: List[Rule] = list(self.__stored)

        # Counts the previews requested, to recognize outdated results
        self.__preview_request = 0
        self.__preview: Optional[FeePreview] = None

        today = datetime.date.today()
        year, month = suggested_collection_month(today)
        self.date_edit.blockSignals(True)
        earliest = min_collection_date(today)
        suggested = collection_date_for(year, month, today)
        self.date_edit.setMinimumDate(
            QDate(earliest.year, earliest.month, earliest.day)
        )
        self.date_edit.setDate(QDate(suggested.year, suggested.month, suggested.day))
        self.date_edit.blockSignals(False)

        self.rules_tree.header().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.changes_tree.header().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.__show_rules()

    def draft(self) -> List[Rule]:
        return list(self.__draft)

    def __show_rules(self, selected: Optional[Rule] = None):
        self.rules_tree.clear()

        for rule in sorted(
            self.__draft, key=lambda r: (r.group_name.casefold(), r.name.casefold())
        ):
            item = QTreeWidgetItem(
                self.rules_tree,
                [
                    rule.name,
                    rule.group_name,
                    ", ".join("{:f}%".format(p) for p in rule.percentages),
                    self.__ranking_text(rule.rank_by),
                    self.__parts_text(rule),
                    self.__conditions_text(rule),
                ],
            )
            item.setData(0, Qt.ItemDataRole.UserRole, self.__index_of(rule))
            if rule is selected:
                self.rules_tree.setCurrentItem(item)

        self.__selection_changed()
        self.__update_preview()

    def __update_preview(self):
        """Shows what saving the draft would change"""
        self.__preview_request += 1
        request = self.__preview_request

        stored, draft = self.__stored, self.draft()
        collection_date = self.date_edit.date().toPython()
        assert isinstance(collection_date, datetime.date)

        self.__preview = None
        self.summary_label.setText(self.tr("Calculating…"))
        self.changes_tree.clear()

        def compute(sql_session):
            assert sql_session is not None
            return preview_rule_changes(sql_session, stored, draft, collection_date)

        def on_success(preview: FeePreview):
            if request == self.__preview_request:
                self.__show_preview(preview)

        def on_error(failure):
            if request == self.__preview_request:
                self.summary_label.setText(
                    self.tr("The fees can't be calculated: {error}").format(
                        error=failure
                    )
                )

        self.db().submit(compute, on_success=on_success, on_error=on_error)

    def __show_preview(self, preview: FeePreview):
        def money(amount: Decimal) -> str:
            return "{:.2f}€".format(amount)

        def change(amount: Decimal) -> str:
            return "{:+.2f}€".format(amount)

        def reduction(total: Decimal) -> str:
            """What discounts take off the undiscounted total"""
            amount = preview.total_undiscounted - total
            share = (
                100 * amount / preview.total_undiscounted
                if preview.total_undiscounted
                else Decimal(0)
            )
            return "{} ({:.1f}%)".format(money(amount), share)

        lines = [
            self.tr(
                "Collection total without one-time fees: "
                "{before} → {after} ({difference})"
            ).format(
                before=money(preview.total_before),
                after=money(preview.total_after),
                difference=change(preview.difference),
            ),
            self.tr(
                "Without any discounts it would be {total}. Discounts reduce "
                "that by {before} now and by {after} after the change."
            ).format(
                total=money(preview.total_undiscounted),
                before=reduction(preview.total_before),
                after=reduction(preview.total_after),
            ),
            self.tr("Members with a discount: {before} → {after}").format(
                before=preview.discounted_before, after=preview.discounted_after
            ),
            self.tr(
                "Members affected: {count} ({more} pay more, {less} pay less)"
            ).format(
                count=len(preview.changes),
                more=preview.paying_more,
                less=preview.paying_less,
            ),
        ]
        if any(rule.id is None and rule.assigned_only for rule in self.__draft):
            lines.append(
                self.tr(
                    "New discounts that have to be assigned have no effect until "
                    "you assign them to members after saving."
                )
            )
        self.summary_label.setText("\n".join(lines))

        self.__preview = preview
        self.__show_members()

    def __show_members(self):
        self.changes_tree.clear()
        preview = self.__preview
        if preview is None:
            return

        def money(amount: Decimal) -> str:
            return "{:.2f}€".format(amount)

        show_all = self.show_discounted_checkbox.isChecked()
        for current in preview.members if show_all else preview.changes:
            QTreeWidgetItem(
                self.changes_tree,
                [
                    current.name,
                    money(current.undiscounted),
                    money(current.before),
                    money(current.after),
                    "{:+.2f}€".format(current.difference),
                    ", ".join(current.rules_before),
                    ", ".join(current.rules_after),
                    (
                        self.tr("Yes")
                        if current.collected
                        else self.tr("No (no SEPA mandate)")
                    ),
                ],
            )

    def __index_of(self, rule: Rule) -> int:
        return next(i for i, current in enumerate(self.__draft) if current is rule)

    def __selected_index(self) -> Optional[int]:
        items = self.rules_tree.selectedItems()
        return items[0].data(0, Qt.ItemDataRole.UserRole) if items else None

    def __selection_changed(self):
        selected = self.__selected_index() is not None
        for button in (self.edit_button, self.duplicate_button, self.remove_button):
            button.setEnabled(selected)

    def __ranking_text(self, ranking: RankBy) -> str:
        return {
            RankBy.Nothing: "",
            RankBy.Sessions: self.tr("Sessions"),
            RankBy.Hours: self.tr("Weekly hours"),
            RankBy.Family: self.tr("Family members"),
        }[ranking]

    def __parts_text(self, rule: Rule) -> str:
        parts = []
        if rule.base_fee:
            parts.append(self.tr("base fee"))
        if rule.fixed_sessions:
            parts.append(self.tr("fixed-fee sessions"))
        if rule.hourly_sessions:
            parts.append(self.tr("hourly sessions"))
        return ", ".join(parts)

    def __conditions_text(self, rule: Rule) -> str:
        conditions = []

        def add(value, text: str):
            if value is not None:
                conditions.append(text.format(value))

        add(rule.min_age, self.tr("age ≥ {}"))
        add(rule.max_age, self.tr("age ≤ {}"))
        add(rule.min_membership_years, self.tr("member for ≥ {} years"))
        if rule.trainer is not None:
            conditions.append(
                self.tr("trainer") if rule.trainer else self.tr("not a trainer")
            )
        if rule.honorary is not None:
            conditions.append(
                self.tr("honorary") if rule.honorary else self.tr("not honorary")
            )
        if rule.assigned_only:
            conditions.append(self.tr("assigned"))
        add(rule.min_children, self.tr("≥ {} children"))
        add(rule.min_adults, self.tr("≥ {} adults"))
        add(rule.max_adults, self.tr("≤ {} adults"))
        add(rule.ranked_adults, self.tr("{} adults ranked"))

        return ", ".join(conditions)

    def __edit_rule(self, rule: Rule, index: Optional[int], store: Callable):
        """Lets the user edit a rule and passes the result to store. index is the
        rule's position in the draft, if it is in there already."""
        others = [x.name for i, x in enumerate(self.__draft) if i != index]
        dialog = DiscountRuleDialog(
            rule,
            other_names=others,
            groups=[x.group_name for x in self.__draft],
            parent=self,
        )
        dialog.accepted.connect(lambda: store(dialog.rule()))
        dialog.finished.connect(dialog.deleteLater)
        dialog.open()

    def __append(self, rule: Rule):
        self.__draft.append(rule)
        self.__show_rules(selected=rule)

    def __add_triggered(self):
        self.__edit_rule(
            Rule(name="", percentages=(Decimal(100),)), None, self.__append
        )

    def __edit_triggered(self):
        index = self.__selected_index()
        if index is None:
            return

        def store(rule: Rule):
            self.__draft[index] = rule
            self.__show_rules(selected=rule)

        self.__edit_rule(self.__draft[index], index, store)

    def __duplicate_triggered(self):
        index = self.__selected_index()
        assert index is not None
        original = self.__draft[index]

        names = {rule.name.casefold() for rule in self.__draft}
        name = self.tr("{name} (copy)").format(name=original.name)
        number = 1
        while name.casefold() in names:
            number += 1
            name = self.tr("{name} (copy {number})").format(
                name=original.name, number=number
            )

        self.__append(replace(original, name=name, id=None))

    def __remove_triggered(self):
        index = self.__selected_index()
        assert index is not None
        rule = self.__draft[index]

        def count_assigned(sql_session):
            assert sql_session is not None
            return sql_session.scalar(
                select(func.count())
                .select_from(MemberDiscount)
                .where(MemberDiscount.rule_id == rule.id)
            )

        assigned = self.db().run_sync(count_assigned) if rule.id is not None else 0

        if assigned:
            answer = QMessageBox.question(
                self,
                self.tr("Delete discount"),
                self.tr(
                    '"{name}" is assigned to {count} member(s), who will lose it. '
                    "Delete it anyway?"
                ).format(name=rule.name, count=assigned),
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        del self.__draft[index]
        self.__show_rules()

    def __save_triggered(self):
        if self.__draft == self.__stored:
            self.reject()
            return

        stored, draft = self.__stored, self.draft()

        def save(sql_session):
            assert sql_session is not None
            with atomic(sql_session):
                save_rules(sql_session, stored, draft)
                sql_session.flush()

        def on_error(failure):
            QMessageBox.critical(
                self,
                self.tr("Database error"),
                self.tr("The operation failed. Reason given:\n{error}").format(
                    error=failure
                ),
            )

        self.submit_once(
            save,
            [self.save_button],
            on_success=lambda _: self.accept(),
            on_error=on_error,
        )

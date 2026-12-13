# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from .compiled_ui_files.ui_SessionDialog import Ui_SessionDialog

from typing import Optional

from decimal import Decimal
import re

from PySide6.QtCore import QModelIndex, QPersistentModelIndex, Qt
from PySide6.QtWidgets import QHeaderView, QMessageBox
from sqlalchemy import select

from memmer.gui import (
    MemmerDialog,
    MemberModel,
    GenericSortFilterProxyModel,
    FormValidator,
    Issue,
    error,
    warning,
)
from memmer import HourlyFeeKey
from memmer.orm import Session, Member, FixedCost
from memmer.queries import compute_hourly_fee
from memmer.utils import is_active, atomic, merge_selection


def is_inactive(member: Member) -> bool:
    return not is_active(member=member)


def _stored(db, entity, ids):
    """The objects with the given ids, without those deleted in the meantime"""
    return [obj for i in ids if (obj := db.get(entity, i)) is not None]


def _member_sort_orders():
    return [
        (MemberModel.Column.LastName, Qt.SortOrder.AscendingOrder),
        (MemberModel.Column.FirstName, Qt.SortOrder.AscendingOrder),
        (MemberModel.Column.City, Qt.SortOrder.AscendingOrder),
    ]


def _member_model(table) -> MemberModel:
    """Returns a table's MemberModel, unwrapping a sort/filter proxy if present"""
    model = table.model()
    if isinstance(model, GenericSortFilterProxyModel):
        model = model.sourceModel()
    assert isinstance(model, MemberModel)
    return model


def _member_at(table, idx: QModelIndex | QPersistentModelIndex) -> Optional[Member]:
    """Resolves the member at a view index, mapping through a proxy if present"""
    model = table.model()
    if isinstance(model, GenericSortFilterProxyModel):
        idx = model.mapToSource(idx)
    return _member_model(table).member_for(idx)


class SessionDialog(MemmerDialog, Ui_SessionDialog):
    def __init__(self, session: Optional[Session] = None, parent=None):
        super().__init__(parent)

        self.setupUi(self)

        self.session = session

        self.__create_models()

        self.__connect_signals()

        self.__init_state()

        # After initialization so that it doesn't count as user input
        self.__setup_validation()

        if self.session is not None:
            self.validator.reveal_all()

    def __setup_validation(self):
        self.validator = FormValidator(self, self.save_button)

        self.validator.add_check(self.__check_name, [self.name_edit])
        self.validator.add_check(
            self.__check_fee,
            [self.fixed_fee_edit],
            triggers=[self.fixed_fee_button.toggled],
        )
        self.validator.add_check(
            self.__check_duration,
            [self.duration_edit],
            triggers=[self.hourly_fee_button.toggled],
        )

    def __check_name(self) -> Optional[Issue]:
        name = self.name_edit.text().strip()
        if len(name) == 0:
            return error(self.tr("Please enter a name"))

        for other in self.sessions():
            if other is not self.session and other.name.casefold() == name.casefold():
                return error(
                    self.tr("A session named '{name}' already exists").format(
                        name=other.name
                    )
                )
        return None

    def __check_fee(self) -> Optional[Issue]:
        if self.fixed_fee_button.isChecked() and self.fixed_fee_edit.value() == 0:
            return warning(self.tr("Participation will be free of charge"))
        return None

    def __check_duration(self) -> Optional[Issue]:
        if not self.hourly_fee_button.isChecked():
            return None
        if self.duration_edit.value() == 0:
            return error(self.tr("Please enter the duration of the weekly lesson"))
        if self.__hourly_rate is None:
            return error(self.tr("No hourly fee is configured"))
        if self.__hourly_rate == 0:
            return warning(
                self.tr(
                    "Participation will be free of charge, as the hourly fee is zero"
                )
            )
        return None

    def __entered_duration(self) -> Decimal:
        return Decimal(f"{self.duration_edit.value():.2f}")

    def __update_hourly_fee(self, *_):
        if self.__hourly_rate is None:
            self.hourly_monthly_fee_value.setText("–")
            return

        fee = compute_hourly_fee(self.__entered_duration(), self.__hourly_rate)
        # Formatted like the values in the spin boxes
        self.hourly_monthly_fee_value.setText(
            self.locale().toString(float(fee), "f", 2) + "€"
        )

    def __create_models(self):
        # The models refer to members by position, so they need a list that
        # doesn't change if someone is created or deleted elsewhere
        members = list(self.members())

        trainers = self.session.trainers if self.session is not None else []
        self.__initial_trainer_ids = {m.id for m in trainers}
        # No inactive_predicate here: the already-associated trainers must stay
        # visible (and thus be preserved on save) even if some have become
        # inactive. The predicate only hides inactive members from the
        # candidate list below, so they can't be newly added.
        self.trainer_table.setModel(
            MemberModel(
                members=members,
                active=trainers,
                parent=self.trainer_table,
            )
        )
        self.trainer_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.trainer_table.horizontalHeader().setSectionResizeMode(
            MemberModel.Column.Age, QHeaderView.ResizeMode.ResizeToContents
        )
        potential_trainers_proxy = GenericSortFilterProxyModel(
            sort_orders=_member_sort_orders(), parent=self.potential_trainers_table
        )
        potential_trainers_proxy.setSourceModel(
            MemberModel(
                members=members,
                inactive=trainers,
                inactive_predicate=is_inactive,
                parent=self.potential_trainers_table,
            )
        )
        self.potential_trainers_table.setModel(potential_trainers_proxy)
        self.potential_traininers_filter.attach(potential_trainers_proxy)
        self.potential_trainers_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.potential_trainers_table.horizontalHeader().setSectionResizeMode(
            MemberModel.Column.Age, QHeaderView.ResizeMode.ResizeToContents
        )

        participants = self.session.members if self.session is not None else []
        self.__initial_participant_ids = {m.id for m in participants}
        # No inactive_predicate here: the already-associated participants must
        # stay visible (and thus be preserved on save) even if some have become
        # inactive. The predicate only hides inactive members from the
        # candidate list below, so they can't be newly added.
        self.session_member_table.setModel(
            MemberModel(
                members=members,
                active=participants,
                parent=self.session_member_table,
            )
        )
        self.session_member_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.session_member_table.horizontalHeader().setSectionResizeMode(
            MemberModel.Column.Age, QHeaderView.ResizeMode.ResizeToContents
        )
        remaining_member_proxy = GenericSortFilterProxyModel(
            sort_orders=_member_sort_orders(), parent=self.remaining_member_table
        )
        remaining_member_proxy.setSourceModel(
            MemberModel(
                members=members,
                inactive=participants,
                inactive_predicate=is_inactive,
                parent=self.remaining_member_table,
            )
        )
        self.remaining_member_table.setModel(remaining_member_proxy)
        self.remaining_member_filter.attach(remaining_member_proxy)
        self.remaining_member_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.remaining_member_table.horizontalHeader().setSectionResizeMode(
            MemberModel.Column.Age, QHeaderView.ResizeMode.ResizeToContents
        )

    def __connect_signals(self):
        self.delete_button.clicked.connect(self.__delete_triggered)
        self.cancel_button.clicked.connect(self.reject)
        self.save_button.clicked.connect(self.__save_triggered)

        self.fixed_fee_button.toggled.connect(
            lambda checked: self.__fixed_fee_model_selected() if checked else None
        )
        self.hourly_fee_button.toggled.connect(
            lambda checked: self.__hourly_fee_model_selected() if checked else None
        )
        self.duration_edit.valueChanged.connect(self.__update_hourly_fee)

        self.trainer_table.activated.connect(self.__trainer_activated)
        self.trainer_table.model().rowsInserted.connect(self.__trainer_count_changed)
        self.trainer_table.model().rowsRemoved.connect(self.__trainer_count_changed)

        self.potential_trainers_table.activated.connect(
            self.__potential_trainer_activated
        )

        self.session_member_table.activated.connect(self.__session_member_activated)
        self.session_member_table.model().rowsInserted.connect(
            self.__session_member_count_changed
        )
        self.session_member_table.model().rowsRemoved.connect(
            self.__session_member_count_changed
        )

        self.remaining_member_table.activated.connect(self.__remaining_member_activated)

    def __init_state(self):
        self.__trainer_count_changed()
        self.__session_member_count_changed()

        self.name_edit.setMaxLength(100)

        def load_hourly_rate(sql_session):
            assert sql_session is not None
            return sql_session.scalar(
                select(FixedCost.cost).where(FixedCost.name == HourlyFeeKey)
            )

        self.__hourly_rate: Optional[Decimal] = self.db().run_sync(load_hourly_rate)
        self.__update_hourly_fee()

        if self.session is None:
            self.delete_button.setEnabled(False)
            self.save_button.setText(self.tr("Create"))
            return

        self.name_edit.setText(self.session.name)

        if self.session.membership_fee is not None:
            self.fee_stack.setCurrentWidget(self.fixed_fee_widget)
            self.fixed_fee_button.setChecked(True)
            self.fixed_fee_edit.setValue(float(self.session.membership_fee))
        else:
            self.fee_stack.setCurrentWidget(self.hourly_fee_widget)
            self.hourly_fee_button.setChecked(True)
            assert self.session.duration is not None
            self.duration_edit.setValue(float(self.session.duration))

    def __fixed_fee_model_selected(self):
        self.fee_stack.setCurrentWidget(self.fixed_fee_widget)

    def __hourly_fee_model_selected(self):
        self.fee_stack.setCurrentWidget(self.hourly_fee_widget)

    def __trainer_count_changed(self, *_):
        title = self.trainers_group.title()

        title = re.sub(r" \([^()]*\)$", "", title)

        title += f" ({self.trainer_table.model().rowCount()})"

        self.trainers_group.setTitle(title)

    def __session_member_count_changed(self, *_):
        title = self.session_member_group.title()

        title = re.sub(r" \([^()]*\)$", "", title)

        title += f" ({self.session_member_table.model().rowCount()})"

        self.session_member_group.setTitle(title)

    def __trainer_activated(self, idx: QModelIndex | QPersistentModelIndex):
        member = _member_at(self.trainer_table, idx)

        if member:
            _member_model(self.trainer_table).make_inactive(member)
            _member_model(self.potential_trainers_table).make_active(member)

    def __potential_trainer_activated(self, idx: QModelIndex | QPersistentModelIndex):
        member = _member_at(self.potential_trainers_table, idx)

        if member:
            _member_model(self.potential_trainers_table).make_inactive(member)
            _member_model(self.trainer_table).make_active(member)

    def __session_member_activated(self, idx: QModelIndex | QPersistentModelIndex):
        member = _member_at(self.session_member_table, idx)

        if member:
            _member_model(self.session_member_table).make_inactive(member)
            _member_model(self.remaining_member_table).make_active(member)

    def __remaining_member_activated(self, idx: QModelIndex | QPersistentModelIndex):
        member = _member_at(self.remaining_member_table, idx)

        if member:
            _member_model(self.remaining_member_table).make_inactive(member)
            _member_model(self.session_member_table).make_active(member)

    def __show_db_error(self, error: Exception):
        QMessageBox.critical(
            self,
            self.tr("Database error"),
            self.tr("The operation failed. Reason given:\n{error}").format(error=error),
        )

    def __delete_triggered(self):
        if not self.session:
            return

        button = QMessageBox.question(
            self,
            self.tr("Delete session?"),
            self.tr("Are you sure you want to delete session '{name}'?").format(
                name=self.session.name
            ),
        )

        if button != QMessageBox.StandardButton.Yes:
            return

        session = self.session
        self.parent_mainwindow().session_about_to_be_deleted.emit(session)

        session_id = session.id

        def delete_task(sql_session):
            assert sql_session is not None
            with atomic(sql_session):
                stored = sql_session.get(Session, session_id)
                if stored is not None:
                    sql_session.delete(stored)

        def on_deleted(_):
            if session in self.sessions():
                self.sessions().remove(session)
            # Detach the members from the deleted session's snapshot so their
            # participating_sessions stay consistent (back_populates).
            session.members = []
            session.trainers = []
            self.parent_mainwindow().session_deleted.emit(session)
            self.accept()

        self.submit_once(
            delete_task,
            [self.save_button, self.delete_button],
            on_success=on_deleted,
            on_error=self.__show_db_error,
        )

    def __save_triggered(self):
        if not self.validator.validate():
            return

        created_session = self.session is None
        session_id = self.session.id if self.session is not None else None

        set_name = self.name_edit.text().strip()
        fixed_fee = self.fixed_fee_button.isChecked()
        set_fee = Decimal(f"{self.fixed_fee_edit.value():.2f}") if fixed_fee else None
        set_duration = None if fixed_fee else self.__entered_duration()

        trainer_model = self.trainer_table.model()
        assert isinstance(trainer_model, MemberModel)
        trainer_ids = [m.id for m in trainer_model.get_members()]

        session_member_model = self.session_member_table.model()
        assert isinstance(session_member_model, MemberModel)
        participant_ids = [m.id for m in session_member_model.get_members()]

        current = self.session
        if created_session or current is None:
            name_changed = fee_changed = trainers_changed = participants_changed = True
        else:
            name_changed = current.name != set_name
            fee_changed = (
                current.membership_fee != set_fee or current.duration != set_duration
            )
            trainers_changed = set(trainer_ids) != self.__initial_trainer_ids
            participants_changed = (
                set(participant_ids) != self.__initial_participant_ids
            )

        changed = (
            created_session
            or name_changed
            or fee_changed
            or trainers_changed
            or participants_changed
        )

        def save_task(sql_session):
            assert sql_session is not None
            with atomic(sql_session):
                if session_id is None:
                    session = Session()
                    sql_session.add(session)
                else:
                    session = sql_session.get(Session, session_id)
                    assert session is not None

                session.name = set_name
                session.membership_fee = set_fee
                session.duration = set_duration

                sql_session.flush()

                if trainers_changed:
                    ids = merge_selection(
                        {m.id for m in session.trainers},
                        self.__initial_trainer_ids,
                        set(trainer_ids),
                    )
                    session.trainers = _stored(sql_session, Member, ids)
                if participants_changed:
                    ids = merge_selection(
                        {m.id for m in session.members},
                        self.__initial_participant_ids,
                        set(participant_ids),
                    )
                    session.members = _stored(sql_session, Member, ids)

                sql_session.flush()
                return (
                    session.id,
                    {m.id for m in session.trainers},
                    {m.id for m in session.members},
                )

        def on_saved(result):
            new_id, stored_trainers, stored_participants = result
            trainers = [m for m in self.members() if m.id in stored_trainers]
            participants = [m for m in self.members() if m.id in stored_participants]

            # Update the detached snapshot in place, reusing the shared Member
            # instances so identity stays consistent across snapshots.
            if created_session:
                snapshot = Session()
                snapshot.id = new_id
                snapshot.name = set_name
                snapshot.membership_fee = set_fee
                snapshot.duration = set_duration
                snapshot.trainers = trainers
                snapshot.members = participants
                self.sessions().append(snapshot)
                self.session = snapshot
                self.parent_mainwindow().session_created.emit(snapshot)
            else:
                assert current is not None
                current.name = set_name
                current.membership_fee = set_fee
                current.duration = set_duration
                if trainers_changed:
                    current.trainers = trainers
                if participants_changed:
                    current.members = participants
                if changed:
                    self.parent_mainwindow().session_changed.emit(current)
            self.accept()

        self.submit_once(
            save_task,
            [self.save_button, self.delete_button],
            on_success=on_saved,
            on_error=self.__show_db_error,
        )

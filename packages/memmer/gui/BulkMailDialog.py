# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from .compiled_ui_files.ui_BulkMailDialog import Ui_BulkMailDialog

from typing import List

from PySide6.QtCore import Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QListWidgetItem,
    QMessageBox,
)

from memmer.gui import MemmerDialog, FilterWidget, GenericSortFilterProxyModel
from memmer.gui.MailSender import commit_own_changes
from memmer.mail import PLACEHOLDERS, TemplateError, validate_template
from memmer.orm import Member
from memmer.queries import queue_bulk
from memmer.utils import active_members


class BulkMailDialog(MemmerDialog, Ui_BulkMailDialog):
    """Writes a mail to several members and puts it into the outbox. Must only
    be opened without uncommitted changes, as it commits."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setupUi(self)

        self.__model = QStandardItemModel(self)
        proxy = GenericSortFilterProxyModel(
            sort_orders=[(0, Qt.SortOrder.AscendingOrder)], parent=self
        )
        proxy.setSourceModel(self.__model)
        self.member_table.setModel(proxy)
        self.member_table.verticalHeader().setVisible(False)
        self.member_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.member_filter = FilterWidget(self)
        self.filter_layout.addWidget(self.member_filter)
        self.member_filter.attach(proxy)
        # After the proxy has been updated
        self.member_filter.filter_changed.connect(self.__update_count)

        self.selection_combo.addItem(self.tr("All active members"))
        self.selection_combo.addItem(self.tr("Participants of selected sessions"))
        for session in sorted(self.sessions(), key=lambda s: s.name):
            item = QListWidgetItem(session.name, self.session_list)
            item.setData(Qt.ItemDataRole.UserRole, session.id)
            item.setCheckState(Qt.CheckState.Unchecked)

        self.placeholder_label.setText(
            self.tr("Placeholders: {placeholders}").format(
                placeholders=", ".join("$" + name for name in PLACEHOLDERS)
            )
        )

        self.selection_combo.currentIndexChanged.connect(self.__apply_selection)
        self.session_list.itemChanged.connect(self.__apply_selection)
        self.__model.itemChanged.connect(self.__update_count)
        self.cancel_button.clicked.connect(self.reject)
        self.queue_button.clicked.connect(self.__queue_triggered)

        self.__apply_selection()

    def __candidates(self) -> List[Member]:
        members = active_members(self.members())

        by_session = self.selection_combo.currentIndex() == 1
        self.session_list.setVisible(by_session)
        if not by_session:
            return members

        chosen = set()
        for row in range(self.session_list.count()):
            item = self.session_list.item(row)
            if item.checkState() == Qt.CheckState.Checked:
                chosen.add(item.data(Qt.ItemDataRole.UserRole))

        return [
            member
            for member in members
            if any(session.id in chosen for session in member.participating_sessions)
        ]

    def __apply_selection(self, *_):
        # The proxy has to learn about removed rows, so no blocking of signals
        self.__model.removeRows(0, self.__model.rowCount())
        self.__model.setHorizontalHeaderLabels([self.tr("Name"), self.tr("Address")])

        for member in self.__candidates():
            name = QStandardItem(f"{member.last_name}, {member.first_name}")
            name.setData(member.id, Qt.ItemDataRole.UserRole)
            name.setCheckable(True)
            # Mails to members without an address can't be sent from here
            if member.email_address:
                name.setCheckState(Qt.CheckState.Checked)
            address = QStandardItem(member.email_address or self.tr("(no address)"))
            self.__model.appendRow([name, address])

        self.member_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.member_table.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self.__update_count()

    def __chosen_ids(self) -> List[int]:
        items = (self.__model.item(row) for row in range(self.__model.rowCount()))
        return [
            item.data(Qt.ItemDataRole.UserRole)
            for item in items
            if item.checkState() == Qt.CheckState.Checked
        ]

    def __hidden_count(self) -> int:
        """The number of checked members that the filter hides"""
        proxy = self.member_table.model()
        assert isinstance(proxy, GenericSortFilterProxyModel)
        shown = sum(
            proxy.index(row, 0).data(Qt.ItemDataRole.CheckStateRole)
            == Qt.CheckState.Checked.value
            for row in range(proxy.rowCount())
        )
        return len(self.__chosen_ids()) - shown

    def __update_count(self, *_):
        count = len(self.__chosen_ids())
        text = self.tr("Recipients: {count}").format(count=count)
        hidden = self.__hidden_count()
        if hidden:
            text += " " + self.tr("({hidden} hidden by the filter)").format(
                hidden=hidden
            )
        self.count_label.setText(text)
        self.queue_button.setEnabled(count > 0)

    def __queue_triggered(self):
        subject = self.subject_edit.text().strip()
        body = self.body_edit.toPlainText()

        try:
            validate_template(subject)
            validate_template(body)
        except TemplateError as error:
            QMessageBox.warning(self, self.tr("Invalid message"), str(error))
            return

        if not subject or not body.strip():
            QMessageBox.warning(
                self,
                self.tr("Invalid message"),
                self.tr("Please enter a subject and a message."),
            )
            return

        ids = self.__chosen_ids()

        hidden = self.__hidden_count()
        if hidden:
            answer = QMessageBox.question(
                self,
                self.tr("Hidden recipients"),
                self.tr(
                    "{hidden} of the {count} recipients are hidden by the filter and "
                    "will get the mail too. Continue?"
                ).format(hidden=hidden, count=len(ids)),
                buttons=QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        def queue(session):
            members = [session.get(Member, member_id) for member_id in ids]
            return queue_bulk(
                session, [m for m in members if m is not None], subject, body
            )

        def on_error(error):
            QMessageBox.critical(
                self,
                self.tr("Database error"),
                self.tr("The operation failed. Reason given:\n{error}").format(
                    error=error
                ),
            )

        self.submit_once(
            commit_own_changes(queue),
            [self.queue_button],
            on_success=lambda _: self.accept(),
            on_error=on_error,
        )

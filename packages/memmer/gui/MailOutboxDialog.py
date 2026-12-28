# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from .compiled_ui_files.ui_MailOutboxDialog import Ui_MailOutboxDialog

from typing import Dict, List, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QInputDialog,
    QLineEdit,
    QMessageBox,
    QTableWidgetItem,
)

from memmer.gui import MemmerDialog, MailSender
from memmer.gui.MailSender import SendReport, commit_own_changes
from memmer.mail import (
    MailAccount,
    MailTransport,
    OutgoingMail,
    PasswordAuthenticator,
    SmtpTransport,
    load_password,
)
from memmer.orm import MailStatus
from memmer.queries import (
    MessageInfo,
    finish_messages,
    list_messages,
    load_account,
    purge_old,
)


class MailOutboxDialog(MemmerDialog, Ui_MailOutboxDialog):
    """Review and sending of the prepared mails. Must only be opened without
    uncommitted changes, as it commits."""

    busy_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setupUi(self)

        self.__messages: Dict[int, MessageInfo] = {}
        self.__busy = False
        self.__sender = MailSender(self.db(), self)

        self.__kind_names = {
            "entry": self.tr("Entry confirmation"),
            "exit": self.tr("Exit confirmation"),
            "bulk": self.tr("Bulk mail"),
        }
        self.__status_names = {
            MailStatus.PENDING.value: self.tr("Pending"),
            MailStatus.SENDING.value: self.tr("May have been sent"),
            MailStatus.SENT.value: self.tr("Sent"),
            MailStatus.FAILED.value: self.tr("Failed"),
            MailStatus.CANCELLED.value: self.tr("Discarded"),
            MailStatus.HANDLED.value: self.tr("Handled"),
        }

        self.__init_table()
        self.__connect_signals()
        self.__set_busy(False)

        self.db().run_sync(commit_own_changes(purge_old))
        self.__reload(select_pending=True)

    def __init_table(self):
        table = self.message_table
        table.setColumnCount(5)
        table.setHorizontalHeaderLabels(
            [
                self.tr("Type"),
                self.tr("Name"),
                self.tr("Address"),
                self.tr("Subject"),
                self.tr("Status"),
            ]
        )
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def __connect_signals(self):
        self.message_table.itemSelectionChanged.connect(self.__selection_changed)
        self.show_finished_checkbox.toggled.connect(lambda _: self.__reload())
        self.send_button.clicked.connect(self.__send_selected)
        self.test_button.clicked.connect(self.__send_test)
        self.handled_button.clicked.connect(
            lambda: self.__finish_selected(MailStatus.HANDLED)
        )
        self.discard_button.clicked.connect(
            lambda: self.__finish_selected(MailStatus.CANCELLED)
        )
        self.stop_button.clicked.connect(self.__sender.cancel)
        self.close_button.clicked.connect(self.reject)
        self.__sender.progress.connect(self.__on_progress)
        self.__sender.finished.connect(self.__on_finished)

    def __reload(self, select_pending: bool = False):
        include_finished = self.show_finished_checkbox.isChecked()
        messages: List[MessageInfo] = self.db().run_sync(
            lambda session: list_messages(session, include_finished)
        )
        selected = set(self.__selected_ids())
        self.__messages = {message.id: message for message in messages}

        table = self.message_table
        table.clearSelection()
        table.setRowCount(len(messages))
        # Selecting rows one by one must add to the selection
        table.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        for row, message in enumerate(messages):
            values = [
                self.__kind_names.get(message.kind, message.kind),
                message.recipient_name,
                message.recipient or self.tr("(no address)"),
                message.subject,
                self.__status_names.get(message.status, message.status),
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setData(Qt.ItemDataRole.UserRole, message.id)
                table.setItem(row, column, item)

            if message.id in selected or (
                select_pending
                and message.status == MailStatus.PENDING.value
                and message.recipient
            ):
                table.selectRow(row)
        table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)

        self.__selection_changed()

    def __selected_ids(self) -> List[int]:
        return [
            index.data(Qt.ItemDataRole.UserRole)
            for index in self.message_table.selectionModel().selectedRows()
        ]

    def __selected(self) -> List[MessageInfo]:
        return [self.__messages[i] for i in self.__selected_ids()]

    def __current(self) -> Optional[MessageInfo]:
        item = self.message_table.currentItem()
        selected = self.__selected()
        if item is not None:
            current = self.__messages.get(item.data(Qt.ItemDataRole.UserRole))
            if current in selected:
                return current

        return selected[0] if selected else None

    def __selection_changed(self):
        message = self.__current()
        if message is None:
            self.preview.clear()
        else:
            text = self.tr("To: {name} <{address}>\nSubject: {subject}").format(
                name=message.recipient_name,
                address=message.recipient or "",
                subject=message.subject,
            )
            if message.error:
                text += "\n" + self.tr("Error: {error}").format(error=message.error)
            self.preview.setPlainText(text + "\n\n" + message.body)

        self.__update_buttons()

    def __update_buttons(self):
        unfinished = [
            message
            for message in self.__selected()
            if message.status
            in (
                MailStatus.PENDING.value,
                MailStatus.FAILED.value,
                MailStatus.SENDING.value,
            )
        ]
        idle = not self.__busy
        self.send_button.setEnabled(idle and any(m.recipient for m in unfinished))
        self.test_button.setEnabled(idle and self.__current() is not None)
        self.handled_button.setEnabled(idle and bool(unfinished))
        self.discard_button.setEnabled(idle and bool(unfinished))

    def __set_busy(self, busy: bool):
        self.__busy = busy
        self.close_button.setEnabled(not busy)
        self.stop_button.setEnabled(busy)
        self.show_finished_checkbox.setEnabled(not busy)
        self.message_table.setEnabled(not busy)
        self.progress_bar.setVisible(busy)
        self.__update_buttons()
        self.busy_changed.emit(busy)

    def __finish_selected(self, status: MailStatus):
        ids = self.__selected_ids()
        self.db().run_sync(
            commit_own_changes(lambda session: finish_messages(session, ids, status))
        )
        self.__reload()

    def __create_transport(self) -> Optional[tuple[MailTransport, MailAccount]]:
        account: MailAccount = self.db().run_sync(load_account)
        if not account.is_complete:
            QMessageBox.warning(
                self,
                self.tr("No mail account"),
                self.tr("Please set up the mail account in the mail settings first."),
            )
            return None

        authenticator = None
        user = self.config().mail_user
        if user:
            password = load_password(account.host, user)
            if password is None:
                password, accepted = QInputDialog.getText(
                    self,
                    self.tr("Mail password"),
                    self.tr("Password of {user} on {host}:").format(
                        user=user, host=account.host
                    ),
                    QLineEdit.EchoMode.Password,
                )
                if not accepted:
                    return None
            authenticator = PasswordAuthenticator(user, password)

        try:
            return SmtpTransport(account, authenticator), account
        except Exception as error:  # noqa: BLE001 - e.g. manipulated settings
            QMessageBox.critical(self, self.tr("Sending failed"), str(error))
            return None

    def __send_selected(self):
        selected = [m for m in self.__selected() if m.recipient]

        stuck = [m.id for m in selected if m.status == MailStatus.SENDING.value]
        if stuck:
            answer = QMessageBox.question(
                self,
                self.tr("Send again?"),
                self.tr(
                    "Some of the selected mails may already have been sent, or are "
                    "being sent from another computer. Send them again?"
                ),
                buttons=QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                selected = [m for m in selected if m.id not in stuck]
                stuck = []

        if not selected:
            return

        created = self.__create_transport()
        if created is None:
            return
        transport, account = created

        self.progress_bar.setRange(0, len(selected))
        self.progress_bar.setValue(0)
        self.status_label.setText(self.tr("Sending…"))
        self.__set_busy(True)
        self.__sender.send(
            transport, [m.id for m in selected], account.delay, resend_ids=stuck
        )

    def __send_test(self):
        message = self.__current()
        assert message is not None

        created = self.__create_transport()
        if created is None:
            return
        transport, account = created

        mail = OutgoingMail(
            recipient=account.sender_address,
            recipient_name=account.sender_name,
            subject=message.subject,
            body=message.body,
        )
        self.progress_bar.setRange(0, 0)
        self.status_label.setText(
            self.tr("Sending a test copy to {address}…").format(
                address=account.sender_address
            )
        )
        self.__set_busy(True)
        self.__sender.send_test(transport, mail)

    def __on_progress(self, current: int, _total: int):
        self.progress_bar.setValue(current)

    def __on_finished(self, report: SendReport):
        self.__set_busy(False)
        self.__reload()

        self.status_label.setText(
            self.tr(
                "Sent: {sent}, failed: {failed}, unclear: {uncertain}, "
                "postponed: {deferred}"
            ).format(
                sent=report.sent,
                failed=report.failed,
                uncertain=report.uncertain,
                deferred=report.deferred,
            )
        )
        if report.error is not None:
            QMessageBox.critical(
                self,
                self.tr("Sending failed"),
                self.tr("Sending was aborted. Reason given:\n{error}").format(
                    error=report.error
                ),
            )

    def reject(self):
        # Closing must not leave a mail in an unknown state
        if not self.__busy:
            super().reject()

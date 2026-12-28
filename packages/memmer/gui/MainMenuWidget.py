# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from .compiled_ui_files.ui_MainMenuWidget import Ui_MainMenuWidget

from typing import Callable

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QMessageBox

from memmer.gui import (
    MemmerWidget,
    FeeSettingsDialog,
    DiscountRulesDialog,
    MailOutboxDialog,
    MailSettingsDialog,
    BulkMailDialog,
)
from memmer.orm import MailStatus
from memmer.queries import list_messages, mails_prepared_key, pending_count
from memmer.utils import has_uncommitted_changes


class MainMenuWidget(MemmerWidget, Ui_MainMenuWidget):
    disconnect_requested = Signal()
    overview_page_requested = Signal()
    tally_page_requested = Signal()
    member_list_page_requested = Signal()
    # Emitted while mails are being sent
    busy_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setupUi(self)

        self.__data_signals_connected = False

        self.__connect_signals()

        self.__init_state()

    def __connect_signals(self):
        self.disconnect_button.clicked.connect(self.disconnect_requested.emit)

        self.commit_button.clicked.connect(self.__commit_changes)

        self.overview_button.clicked.connect(self.overview_page_requested.emit)

        self.tally_button.clicked.connect(self.tally_page_requested.emit)

        self.member_list_button.clicked.connect(self.member_list_page_requested.emit)

        self.fee_settings_button.clicked.connect(self.__edit_fee_settings)

        self.discounts_button.clicked.connect(self.__edit_discounts)

        self.mail_button.clicked.connect(
            lambda: self.__with_clean_session(self.__open_outbox)
        )

        self.bulk_mail_button.clicked.connect(
            lambda: self.__with_clean_session(self.__write_bulk_mail)
        )

        self.mail_settings_button.clicked.connect(self.__edit_mail_settings)

    def __init_state(self):
        pass

    def opened(self, first_time: bool):
        if not self.__data_signals_connected:
            self.__data_signals_connected = True
            window = self.parent_mainwindow()
            for signal in (
                window.member_created,
                window.member_changed,
                window.member_deleted,
            ):
                signal.connect(lambda _: self.__update_mail_count())

        self.__update_mail_count()

    def __update_mail_count(self):
        def show(count: int):
            label = self.tr("Mail outbox")
            self.mail_button.setText(f"{label} ({count})" if count else label)

        self.db().submit(pending_count, on_success=show)

    def __with_clean_session(self, then: Callable[[], None]):
        """Calls ``then`` once there are no uncommitted changes, as sending mails
        commits"""

        def decide(has_changes: bool):
            if not has_changes:
                then()
                return

            answer = QMessageBox.question(
                self,
                self.tr("Unsaved changes"),
                self.tr(
                    "There are unsaved changes. They must be committed before mails "
                    "can be handled. Commit them now?"
                ),
                buttons=QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
            )
            if answer == QMessageBox.StandardButton.Yes:
                self.__commit_changes(on_committed=then)

        self.db().submit(has_uncommitted_changes, on_success=decide)

    def __open_outbox(self):
        dialog = MailOutboxDialog(parent=self)
        dialog.busy_changed.connect(self.busy_changed)
        dialog.finished.connect(lambda _: self.__update_mail_count())
        dialog.open()

    def __write_bulk_mail(self):
        dialog = BulkMailDialog(parent=self)
        dialog.accepted.connect(self.__open_outbox)
        dialog.open()

    def __edit_mail_settings(self):
        dialog = MailSettingsDialog(parent=self)
        dialog.accepted.connect(
            lambda: self.status_changed.emit(self.tr("Mail settings saved"))
        )
        dialog.open()

    def __offer_outbox(self):
        """Opens the outbox if there are mails that can be sent"""

        def offer(messages):
            if any(
                m.status == MailStatus.PENDING.value and m.recipient for m in messages
            ):
                self.__open_outbox()

        self.__update_mail_count()
        self.db().submit(list_messages, on_success=offer)

    def __edit_fee_settings(self):
        dialog = FeeSettingsDialog(parent=self)
        dialog.accepted.connect(
            lambda: self.status_changed.emit(self.tr("Fee settings saved"))
        )
        # Modal, as other dialogs compute fees from these values
        dialog.open()

    def __edit_discounts(self):
        dialog = DiscountRulesDialog(parent=self)
        dialog.accepted.connect(
            lambda: self.status_changed.emit(self.tr("Discount rules saved"))
        )
        # Modal, as other dialogs compute fees from these rules
        dialog.open()

    def __commit_changes(self, *_, on_committed=None):
        self.status_changed.emit(self.tr("Committing changes…"))
        self.commit_button.setEnabled(False)

        def on_success(mails_prepared: bool):
            self.commit_button.setEnabled(True)
            self.status_changed.emit(self.tr("Changes committed"))
            if on_committed is not None:
                on_committed()
            elif mails_prepared:
                self.__offer_outbox()
            else:
                self.__update_mail_count()

        def on_error(error):
            self.commit_button.setEnabled(True)
            self.status_changed.emit(self.tr("Commit failed"))
            QMessageBox.critical(
                self,
                self.tr("Commit failed"),
                self.tr(
                    "The changes could not be committed. Reason given:\n{error}"
                ).format(error=error),
            )

        def commit(session):
            session.commit()
            return session.info.pop(mails_prepared_key, False)

        self.db().submit(commit, on_success=on_success, on_error=on_error)

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from .compiled_ui_files.ui_MainMenuWidget import Ui_MainMenuWidget

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QMessageBox

from memmer.gui import MemmerWidget, FeeSettingsDialog, DiscountRulesDialog


class MainMenuWidget(MemmerWidget, Ui_MainMenuWidget):
    disconnect_requested = Signal()
    overview_page_requested = Signal()
    tally_page_requested = Signal()
    member_list_page_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setupUi(self)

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

    def __init_state(self):
        pass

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

    def __commit_changes(self):
        self.status_changed.emit(self.tr("Committing changes…"))
        self.commit_button.setEnabled(False)

        def on_success(_):
            self.commit_button.setEnabled(True)
            self.status_changed.emit(self.tr("Changes committed"))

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

        self.db().commit(on_success=on_success, on_error=on_error)

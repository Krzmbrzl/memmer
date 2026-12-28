# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from .compiled_ui_files.ui_MainWindow import Ui_MainWindow

from typing import Callable, List, Optional, Set

from PySide6.QtWidgets import QApplication, QDialog, QMainWindow, QMessageBox
from PySide6.QtCore import Signal

from memmer.orm import Member, Session
from memmer.utils import (
    load_config,
    save_config,
    has_uncommitted_changes,
    MemmerConfig,
    ConnectionParameter,
    DataManager,
)
from memmer.gui import MemmerWidget, MemberDialog, SessionDialog, DatabaseController


class MainWindow(QMainWindow, Ui_MainWindow):
    session_about_to_be_deleted = Signal(Session)
    session_deleted = Signal(Session)
    session_created = Signal(Session)
    session_changed = Signal(Session)
    member_deleted = Signal(Member)
    member_about_to_be_deleted = Signal(Member)
    member_created = Signal(Member)
    member_changed = Signal(Member)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)

        self.config: MemmerConfig = load_config()
        # Owns the DB session on a dedicated thread; all DB access is serialized
        # through it.
        self.db_controller = DatabaseController(self)
        self.data_manager = None
        self.__connected = False
        self.__shutting_down = False
        # Set once the shutdown is complete
        self.__may_close = False
        # Whether a tally or a member list is being created, or mails are being sent
        self.__busy = False
        self.__showing_error = False
        self.__opened_widgets: Set[MemmerWidget] = set()

        self.__connect_signals()

        self.__init_state()

    def __connect_signals(self):
        self.db_controller.changes_discarded.connect(self.__reload_data)
        self.db_controller.unhandled_error.connect(self.__show_unhandled_error)

        self.statusbar.messageChanged.connect(self.__status_update)

        self.connect_page.connected.connect(self.__connection_established)
        self.connect_page.connection_verified.connect(self.__remember_connection)
        self.connect_page.status_changed.connect(self.__status_update)

        self.main_menu.disconnect_requested.connect(self.__disconnect)
        self.main_menu.status_changed.connect(self.__status_update)
        # Don't quit while mails are being sent
        self.main_menu.busy_changed.connect(self.__busy_changed)
        self.main_menu.overview_page_requested.connect(
            lambda: self.__switch_to(self.overview_page)
        )
        self.main_menu.tally_page_requested.connect(
            lambda: self.__switch_to(self.tally_page)
        )
        self.main_menu.member_list_page_requested.connect(
            lambda: self.__switch_to(self.member_list_page)
        )

        self.tally_page.main_menu_requested.connect(
            lambda: self.__switch_to(self.main_menu)
        )
        self.tally_page.status_changed.connect(self.__status_update)
        # Block starting edits while a tally is being created.
        self.tally_page.busy_changed.connect(self.__busy_changed)

        self.member_list_page.main_menu_requested.connect(
            lambda: self.__switch_to(self.main_menu)
        )
        self.member_list_page.status_changed.connect(self.__status_update)
        # Block starting edits while a list is being generated.
        self.member_list_page.busy_changed.connect(self.__busy_changed)

        self.overview_page.main_menu_requested.connect(
            lambda: self.__switch_to(self.main_menu)
        )

        self.new_member_action.triggered.connect(lambda: self.edit_member())
        self.new_session_action.triggered.connect(lambda: self.edit_session())

        self.session_deleted.connect(
            lambda session: self.__status_update(
                self.tr("Session '{name}' deleted").format(name=session.name)
            )
        )
        self.session_created.connect(
            lambda session: self.__status_update(
                self.tr("Session '{name}' created").format(name=session.name)
            )
        )

        self.member_deleted.connect(
            lambda member: self.__status_update(
                self.tr("Member '{first_name} {last_name}' deleted").format(
                    first_name=member.first_name, last_name=member.last_name
                )
            )
        )
        self.member_created.connect(
            lambda member: self.__status_update(
                self.tr("Member '{first_name} {last_name}' created").format(
                    first_name=member.first_name, last_name=member.last_name
                )
            )
        )

    def __init_state(self):
        self.setWindowTitle("Memmer")

        self.__status_update(status=None)

        if self.config.db_backend is not None and self.config.db_name is not None:
            # Only set connection parameter if the config contains the required fields
            # If not, we assume that we start fully with defaults
            self.connect_page.connection_parameter = ConnectionParameter.from_config(
                self.config
            )

        self.__switch_to(self.connect_page)

    def open_editors(self) -> List[MemberDialog | SessionDialog]:
        """The member and session dialogs that are currently open"""
        return [
            dialog
            for dialog in self.findChildren(QDialog)
            if isinstance(dialog, (MemberDialog, SessionDialog)) and dialog.isVisible()
        ]

    def edit_member(self, member: Optional[Member] = None):
        """Shows a dialog for the given member, or for a new one"""
        for dialog in self.open_editors():
            if (
                member is not None
                and isinstance(dialog, MemberDialog)
                and dialog.member is member
            ):
                dialog.raise_()
                dialog.activateWindow()
                return

        MemberDialog(member=member, parent=self).show()

    def edit_session(self, session: Optional[Session] = None):
        """Shows a dialog for the given session, or for a new one"""
        for dialog in self.open_editors():
            if (
                session is not None
                and isinstance(dialog, SessionDialog)
                and dialog.session is session
            ):
                dialog.raise_()
                dialog.activateWindow()
                return

        SessionDialog(session=session, parent=self).show()

    def __close_editors(self):
        for dialog in self.open_editors():
            dialog.reject()

    def __switch_to(self, widget):
        old = self.page_stack.currentWidget()

        if isinstance(old, MemmerWidget):
            old.closed()

        if isinstance(widget, MemmerWidget):
            widget.opened(widget not in self.__opened_widgets)
            self.__opened_widgets.add(widget)

        self.page_stack.setCurrentWidget(widget)

    def __show_unhandled_error(self, message: str):
        # The same cause tends to make many tasks fail. Don't pile up boxes.
        if self.__showing_error:
            return

        self.__showing_error = True
        QMessageBox.critical(
            self,
            self.tr("Database error"),
            self.tr("The operation failed. Reason given:\n{error}").format(
                error=message
            ),
        )
        self.__showing_error = False

    def __busy_changed(self, busy: bool):
        self.__busy = busy
        self.menu_new.setEnabled(not busy)

    def __status_update(self, status: Optional[str]):
        if status:
            self.statusbar.showMessage(status, timeout=5000)
        else:
            self.statusbar.showMessage(self.tr("Ready"))

    def __remember_connection(self, params: ConnectionParameter):
        ConnectionParameter.to_config(params, self.config)
        save_config(self.config)

    def __connection_established(self):
        # The session was created and is owned by the controller's DB thread.
        self.__connected = True
        self.data_manager = DataManager(controller=self.db_controller)
        # Pages fill their widgets when first opened; redo that with the new data
        self.__opened_widgets.clear()

        self.__switch_to(self.main_menu)

        self.__status_update(status=self.tr("Connected"))

        self.menu_new.setEnabled(True)

    def __reload_data(self):
        if not self.__connected:
            return

        self.__close_editors()
        self.data_manager = DataManager(controller=self.db_controller)
        self.__opened_widgets.clear()
        self.__switch_to(self.main_menu)

    def __disconnect(self, on_done: Optional[Callable[[], None]] = None):
        if not self.__connected:
            self.__finish_disconnect()
            if on_done is not None:
                on_done()
            return

        # They belong to the database that is being left
        self.__close_editors()

        def check(session):
            return session is not None and has_uncommitted_changes(session)

        def decide(has_changes: bool):
            commit = False
            if has_changes:
                answer = QMessageBox.question(
                    self,
                    self.tr("Uncommitted changes"),
                    self.tr("Do you want to persist your modifications?"),
                    buttons=QMessageBox.StandardButton.Yes
                    | QMessageBox.StandardButton.No,
                )
                commit = answer == QMessageBox.StandardButton.Yes

            if commit:
                self.__status_update(self.tr("Committing changes…"))

            def finished(_):
                self.__finish_disconnect(committed=commit)
                if on_done is not None:
                    on_done()

            # teardown commits or rolls back, then closes the session and the
            # tunnel, all on the DB thread.
            self.db_controller.teardown(
                commit,
                on_success=finished,
                on_error=self.__disconnect_failed,
            )

        self.db_controller.submit(
            check, on_success=decide, on_error=self.__disconnect_failed
        )

    def __disconnect_failed(self, error: Exception):
        # Allow another close attempt if the shutdown-triggered disconnect failed.
        self.__shutting_down = False
        self.__status_update(self.tr("Disconnecting failed"))
        QMessageBox.critical(
            self,
            self.tr("Disconnecting failed"),
            self.tr("The database operation failed. Reason given:\n{error}").format(
                error=error
            ),
        )

    def __finish_disconnect(self, committed: bool = False):
        self.__connected = False
        self.data_manager = None

        if committed:
            self.__status_update(self.tr("Changes committed"))

        save_config(self.config)

        self.__switch_to(self.connect_page)

        self.__status_update(status=self.tr("Disconnected"))

        self.menu_new.setEnabled(False)

    def closeEvent(self, event):
        # Disconnecting (and the optional commit) runs asynchronously on the DB
        # thread and may show a modal dialog. Closing the window right away would
        # drop that pending work and, because the modal dialog re-enters the
        # event loop, leave "quit on last window closed" unable to fire — so the
        # process would keep running with no window. Keep the window open until
        # the shutdown finished, then quit explicitly.
        if self.__may_close:
            super().closeEvent(event)
            return

        event.ignore()

        # Closing again must not end the program before e.g. the commit is done
        if self.__shutting_down:
            return

        # Disconnecting would ask about committing a tally that hasn't been
        # reviewed yet
        if self.__busy:
            QMessageBox.warning(
                self,
                self.tr("Still busy"),
                self.tr("Please wait until the current task is finished."),
            )
            return

        self.__shutting_down = True
        self.__disconnect(on_done=self.__quit)

    def __quit(self):
        self.db_controller.shutdown()
        # Quitting closes the window, which has to be accepted then
        self.__may_close = True
        QApplication.quit()

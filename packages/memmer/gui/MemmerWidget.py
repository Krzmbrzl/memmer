# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from typing import TYPE_CHECKING, Any, Callable, List

from PySide6.QtWidgets import QAbstractButton, QWidget, QDialog
from PySide6.QtCore import Signal, Slot, QObject

from memmer.orm import Member, Session

if TYPE_CHECKING:
    # This creates cyclic imports, so we only want to do this to bring in the
    # symbol for type-checking but not at runtime
    # See https://stackoverflow.com/a/39757388
    from memmer.gui import MainWindow


class MemmerBase:
    status_changed = Signal(str)

    def parent_mainwindow(self) -> "MainWindow":
        from memmer.gui import MainWindow

        parent = self.qt_parent()
        while parent is not None and type(parent) is not MainWindow:
            parent = parent.parent()

        assert parent is not None

        return parent

    def qt_parent(self) -> QObject:
        raise RuntimeError("Should have been overridden")

    def db(self):
        """The DatabaseController through which all DB access is serialized."""
        controller = self.parent_mainwindow().db_controller

        assert controller is not None

        return controller

    def config(self):
        config = self.parent_mainwindow().config

        assert config is not None

        return config

    def sessions(self) -> List[Session]:
        manager = self.parent_mainwindow().data_manager

        assert manager is not None

        return manager.sessions

    def members(self) -> List[Member]:
        manager = self.parent_mainwindow().data_manager

        assert manager is not None

        return manager.members

    @Slot(bool)
    def opened(self, first_time: bool):
        pass

    @Slot()
    def closed(self):
        pass


class MemmerWidget(QWidget, MemmerBase):
    def __init__(self, parent=None):
        super().__init__(parent=parent)

    def qt_parent(self):
        return super().parent()


class MemmerDialog(QDialog, MemmerBase):
    def __init__(self, parent=None):
        super().__init__(parent=parent)

    def qt_parent(self):
        return super().parent()

    def submit_once(
        self,
        task: Callable[..., Any],
        buttons: List[QAbstractButton],
        on_success: Callable[[Any], None],
        on_error: Callable[[Exception], None],
    ):
        """Submits a change, with the buttons that would trigger it again disabled
        until it is done"""
        enabled = [button for button in buttons if button.isEnabled()]
        for button in enabled:
            button.setEnabled(False)

        def failed(error: Exception):
            for button in enabled:
                button.setEnabled(True)
            on_error(error)

        self.db().submit(task, on_success=on_success, on_error=failed)

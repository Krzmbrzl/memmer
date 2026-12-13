# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from .compiled_ui_files.ui_FilterWidget import Ui_FilterWidget
from .GenericSortFilterProxyModel import GenericSortFilterProxyModel

from typing import Optional

from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Signal


class FilterWidget(QWidget, Ui_FilterWidget):
    filter_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setupUi(self)

        self.__proxy: Optional[GenericSortFilterProxyModel] = None

        # Filter live as the user types; the button re-applies the current text
        self.lineEdit.textChanged.connect(self.filter_changed)
        self.clear_button.clicked.connect(
            lambda: self.lineEdit.clear()
        )

    def attach(self, proxy: GenericSortFilterProxyModel) -> None:
        """Lets this widget drive the given proxy's row filter, instead of any
        previously attached one"""
        if self.__proxy is not None:
            self.filter_changed.disconnect(self.__proxy.set_filter_string)
        self.__proxy = proxy
        self.filter_changed.connect(proxy.set_filter_string)
        proxy.set_filter_string(self.lineEdit.text())

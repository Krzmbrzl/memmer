# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from .compiled_ui_files.ui_OverviewWidget import Ui_OverviewWidget

from typing import Optional

from PySide6.QtWidgets import QHeaderView
from PySide6.QtCore import Signal, Qt, QModelIndex, QPersistentModelIndex


from memmer.gui import (
    MemmerWidget,
    MemberModel,
    SessionModel,
    MemberDialog,
    SessionDialog,
    GenericSortFilterProxyModel,
)
from memmer.orm import Member, Session

from sqlalchemy import select


class OverviewWidget(MemmerWidget, Ui_OverviewWidget):
    main_menu_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setupUi(self)

        # The overview's source models, kept so the data signals can update them
        self.__member_model: Optional[MemberModel] = None
        self.__session_model: Optional[SessionModel] = None
        self.__data_signals_connected = False

        self.__connect_signals()

        self.__init_state()

    def __connect_signals(self):
        self.back_button.clicked.connect(self.main_menu_requested.emit)

        self.member_table.activated.connect(self.__member_activated)

        self.session_table.activated.connect(self.__session_activated)

    def __init_state(self):
        pass

    def opened(self, first_time: bool):
        if first_time:
            member_proxy = GenericSortFilterProxyModel(
                sort_orders=[
                    (MemberModel.Column.LastName, Qt.SortOrder.AscendingOrder),
                    (MemberModel.Column.FirstName, Qt.SortOrder.AscendingOrder),
                    (MemberModel.Column.City, Qt.SortOrder.AscendingOrder),
                ],
                parent=self.member_table,
            )
            self.__member_model = MemberModel(self.members(), parent=self.member_table)
            member_proxy.setSourceModel(self.__member_model)

            self.member_table.setModel(member_proxy)

            self.member_table.horizontalHeader().setSectionResizeMode(
                QHeaderView.ResizeMode.Stretch
            )
            self.member_table.horizontalHeader().setSectionResizeMode(
                MemberModel.Column.Age, QHeaderView.ResizeMode.ResizeToContents
            )
            self.member_table.sortByColumn(
                MemberModel.Column.LastName, Qt.SortOrder.AscendingOrder
            )

            self.member_filter.attach(member_proxy)

            session_proxy = GenericSortFilterProxyModel(
                sort_orders=[
                    (SessionModel.Column.Name, Qt.SortOrder.AscendingOrder),
                ],
                parent=self.member_table,
            )
            self.__session_model = SessionModel(self.sessions(), self.session_table)
            session_proxy.setSourceModel(self.__session_model)

            self.session_table.setModel(session_proxy)

            self.session_table.horizontalHeader().setSectionResizeMode(
                QHeaderView.ResizeMode.Stretch
            )
            self.session_table.horizontalHeader().setSectionResizeMode(
                SessionModel.Column.Participants,
                QHeaderView.ResizeMode.ResizeToContents,
            )
            self.session_table.sortByColumn(
                SessionModel.Column.Name, Qt.SortOrder.AscendingOrder
            )

            self.session_filter.attach(session_proxy)

            if not self.__data_signals_connected:
                self.__data_signals_connected = True
                self.__connect_data_signals()

    def __connect_data_signals(self):
        """Keeps the tables in sync with member/session create/edit/delete.

        The dialogs update the shared snapshot lists and emit these signals; the
        overview only has to refresh the affected rows."""
        window = self.parent_mainwindow()

        window.member_created.connect(self.__member_created)
        window.member_changed.connect(self.__member_changed)
        window.member_deleted.connect(self.__member_deleted)

        window.session_created.connect(self.__session_created)
        window.session_changed.connect(self.__session_changed)
        window.session_deleted.connect(self.__session_deleted)

    def __member_created(self, _member: Member):
        assert self.__member_model is not None and self.__session_model is not None
        self.__member_model.reload()
        # A new member may already participate in sessions
        self.__session_model.refresh_participant_counts()

    def __member_changed(self, member: Member):
        assert self.__member_model is not None and self.__session_model is not None
        self.__member_model.member_updated(member)
        # Sessions, activity or participation may have changed
        self.__session_model.refresh_participant_counts()

    def __member_deleted(self, _member: Member):
        assert self.__member_model is not None and self.__session_model is not None
        self.__member_model.reload()
        self.__session_model.refresh_participant_counts()

    def __session_created(self, _session: Session):
        assert self.__session_model is not None
        self.__session_model.reload()

    def __session_changed(self, session: Session):
        assert self.__session_model is not None
        self.__session_model.session_updated(session)

    def __session_deleted(self, _session: Session):
        assert self.__session_model is not None
        self.__session_model.reload()

    def __member_activated(self, index: QModelIndex | QPersistentModelIndex):
        model = index.model()
        assert isinstance(model, GenericSortFilterProxyModel)
        source = model.sourceModel()
        assert isinstance(source, MemberModel)
        member: Optional[Member] = source.member_for(model.mapToSource(index))

        if member is not None:
            dialog = MemberDialog(member=member, parent=self)

            dialog.show()

    def __session_activated(self, index: QModelIndex | QPersistentModelIndex):
        model = index.model()
        assert isinstance(model, GenericSortFilterProxyModel)
        source = model.sourceModel()
        assert isinstance(source, SessionModel)

        session: Optional[Session] = source.session_for(model.mapToSource(index))

        if session is not None:
            dialog = SessionDialog(session=session, parent=self)

            dialog.show()

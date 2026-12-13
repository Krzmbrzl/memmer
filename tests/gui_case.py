# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""A main window connected to a temporary SQLite database, without a display"""

import datetime
import os
import sys
import time
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QMessageBox
from sqlalchemy.orm import Session as DBSession

from memmer import BasicFeeAdultsKey, BasicFeeTrainersKey, BasicFeeYouthsKey
from memmer.gui import MainWindow
from memmer.orm import FixedCost, Gender, Member
from memmer.utils.config import DBBackend, MemmerConfig
from memmer.utils.connection import ConnectionParameter
from memmer.utils import DataManager
from memmer.utils.schema import upgrade_schema

from tests.db_backends import DatabaseTestCase

application = QApplication.instance() or QApplication([])


def new_member(first_name: str = "Ada", **kwargs) -> Member:
    values = dict(
        first_name=first_name,
        last_name="Test",
        birthday=datetime.date(1990, 1, 1),
        gender=Gender.Diverse,
        street="Street",
        street_number="1",
        postal_code="01067",
        city="Dresden",
        entry_date=datetime.date(2020, 1, 1),
    )
    values.update(kwargs)
    return Member(**values)


class GuiTestCase(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        upgrade_schema(self.engine)
        with DBSession(self.engine) as session:
            session.add_all(
                [
                    FixedCost(name=BasicFeeAdultsKey, cost=5),
                    FixedCost(name=BasicFeeYouthsKey, cost=4),
                    FixedCost(name=BasicFeeTrainersKey, cost=1),
                ]
            )
            self.populate(session)
            session.commit()

        # Neither read nor write the user's configuration
        main_window = sys.modules["memmer.gui.MainWindow"]
        self.saved_configs = []
        self.patch(main_window, "load_config", return_value=MemmerConfig())
        self.patch(
            main_window,
            "save_config",
            side_effect=lambda config: self.saved_configs.append(config),
        )
        # Modal boxes would block the test
        self.errors = self.patch(QMessageBox, "critical")
        self.warnings = self.patch(QMessageBox, "warning")
        self.questions = self.patch(
            QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes
        )

        self.window = MainWindow()
        self.addCleanup(self.__close_window)

    def populate(self, session: DBSession) -> None:
        """Adds the data the test needs before the GUI connects"""

    def patch(self, target, name: str, **kwargs):
        patcher = mock.patch.object(target, name, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def __close_window(self):
        self.window.db_controller.teardown(False).result()
        self.window.db_controller.shutdown()
        self.window.deleteLater()
        application.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def wait_until(self, condition, seconds: float = 10):
        end = time.monotonic() + seconds
        while not condition():
            self.assertLess(time.monotonic(), end, "Timed out")
            application.processEvents()
            time.sleep(0.005)

    def settle(self):
        """Lets the DB thread finish and delivers its results"""
        for _ in range(3):
            self.window.db_controller.run_sync(lambda session: None)
            application.processEvents()

    def connect(self, path=None):
        database = path or self.url.database
        assert database is not None
        self.window.connect_page.connection_parameter = ConnectionParameter(
            db_backend=DBBackend.SQLite, database=database
        )
        self.window.connect_page.connect_button.click()
        self.settle()

    def query(self, statement):
        """The result of a statement as seen by the GUI's session"""

        def task(session):
            assert session is not None
            return session.execute(statement).all()

        return self.window.db_controller.run_sync(task)

    @property
    def data(self) -> DataManager:
        assert self.window.data_manager is not None
        return self.window.data_manager

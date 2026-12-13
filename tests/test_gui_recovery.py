# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import unittest

from sqlalchemy import select

from memmer.gui import SessionDialog
from memmer.orm import FixedCost, Session

from tests.gui_case import GuiTestCase


class TestDiscardedChanges(GuiTestCase):
    def test_window_reloads_if_changes_are_lost(self):
        self.connect()
        dialog = SessionDialog(parent=self.window)
        dialog.name_edit.setText("Dance")
        dialog.save_button.click()
        self.settle()
        self.assertEqual(len(self.data.sessions), 1)

        def fail(session):
            # Names are unique, and this isn't protected by a savepoint
            session.add(FixedCost(name="Basic fee (adults)", cost=1))
            session.flush()

        self.window.db_controller.submit(fail)
        self.settle()

        self.assertEqual(self.query(select(Session.name)), [])
        self.assertEqual(self.data.sessions, [])

    def test_blocking_reads_report_lost_changes_too(self):
        self.connect()
        dialog = SessionDialog(parent=self.window)
        dialog.name_edit.setText("Dance")
        dialog.save_button.click()
        self.settle()

        def fail(session):
            session.add(FixedCost(name="Basic fee (adults)", cost=1))
            session.flush()

        # As used while building dialogs
        with self.assertRaises(Exception):
            self.window.db_controller.run_sync(fail)
        self.settle()

        self.assertEqual(self.data.sessions, [])
        self.errors.assert_called_once()
        self.assertIn("discarded", self.errors.call_args.args[2])


if __name__ == "__main__":
    unittest.main()

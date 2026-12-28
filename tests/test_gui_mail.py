# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime
import sys
import unittest

from PySide6.QtWidgets import QMessageBox
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from memmer.gui import (
    BulkMailDialog,
    MailOutboxDialog,
    MailSettingsDialog,
    MemberDialog,
)
from memmer.mail import (
    MailAccount,
    MailDeferred,
    MailError,
    MailRejected,
    MailTransport,
    MailUncertain,
)
from memmer.orm import MailKind, MailMessage, Member, Setting
from memmer.queries import load_template, save_account, save_template

from tests.gui_case import GuiTestCase, new_member


class FakeTransport(MailTransport):
    def __init__(self):
        self.sent = []
        self.open_error = None
        self.send_error = None
        self.send_exception = MailRejected

    def open(self):
        if self.open_error:
            raise MailError(self.open_error)

    def send(self, mail):
        if self.send_error:
            raise self.send_exception(self.send_error)
        self.sent.append(mail)

    def close(self):
        pass


class TestMail(GuiTestCase):
    def populate(self, session: DBSession) -> None:
        for kind in (MailKind.ENTRY, MailKind.EXIT):
            template = load_template(session, kind)
            template.enabled = True
            save_template(session, kind, template)
        save_account(
            session,
            MailAccount(
                host="mail.example.org", sender_address="c@example.org", delay=0
            ),
        )
        session.add(new_member(email_address="ada@example.org"))

    def setUp(self):
        super().setUp()
        self.transport = FakeTransport()
        self.patch(
            sys.modules["memmer.gui.MailOutboxDialog"],
            "SmtpTransport",
            side_effect=lambda *args: self.transport,
        )
        self.connect()

    def exit_member(self):
        """Gives the member an exit date through their dialog"""
        dialog = MemberDialog(member=self.data.members[0], parent=self.window)
        dialog.exited_checkbox.setChecked(True)
        dialog.save_button.click()
        self.settle()

    def stored_statuses(self):
        with DBSession(self.engine) as session:
            return session.scalars(
                select(MailMessage.status).order_by(MailMessage.id)
            ).all()

    def outbox(self) -> MailOutboxDialog:
        self.settle()
        (dialog,) = [
            d for d in self.window.findChildren(MailOutboxDialog) if d.isVisible()
        ]
        return dialog

    def wait_for_sender(self, dialog):
        self.wait_until(dialog.close_button.isEnabled)

    def test_commit_offers_the_outbox_and_mails_can_be_sent(self):
        self.exit_member()
        # Not committed yet
        self.assertEqual(self.stored_statuses(), [])

        self.window.main_menu.commit_button.click()
        dialog = self.outbox()
        self.assertEqual(self.stored_statuses(), ["pending"])

        dialog.send_button.click()
        self.wait_for_sender(dialog)

        self.assertEqual([m.recipient for m in self.transport.sent], ["ada@example.org"])
        self.assertEqual(self.stored_statuses(), ["sent"])
        self.errors.assert_not_called()

    def test_failures_are_recorded(self):
        self.exit_member()
        self.window.main_menu.commit_button.click()
        dialog = self.outbox()

        self.transport.open_error = "wrong password"
        dialog.send_button.click()
        self.wait_for_sender(dialog)
        self.assertEqual(self.stored_statuses(), ["pending"])
        self.errors.assert_called_once()

        self.transport.open_error = None
        self.transport.send_error = "no such user"
        dialog.message_table.selectRow(0)
        dialog.send_button.click()
        self.wait_for_sender(dialog)
        self.assertEqual(self.stored_statuses(), ["failed"])

    def queue_bulk_mails(self, count):
        """Returns the outbox with ``count`` pending mails"""
        for index in range(count):
            dialog = BulkMailDialog(parent=self.window.main_menu)
            dialog.subject_edit.setText(f"News {index}")
            dialog.body_edit.setPlainText("Hello")
            dialog.queue_button.click()
            self.settle()
        self.window.main_menu.mail_button.click()
        return self.outbox()

    def send_all(self, dialog):
        dialog.message_table.selectAll()
        dialog.send_button.click()
        self.wait_for_sender(dialog)

    def test_failed_resend_stays_unclear(self):
        dialog = self.queue_bulk_mails(1)
        self.transport.send_error = "timeout"
        self.transport.send_exception = MailUncertain
        self.send_all(dialog)
        self.assertEqual(self.stored_statuses(), ["sending"])

        self.transport.open_error = "unreachable"
        self.send_all(dialog)
        self.assertEqual(self.stored_statuses(), ["sending"])

        self.transport.open_error = None
        self.transport.send_exception = MailRejected
        self.send_all(dialog)
        self.assertEqual(self.stored_statuses(), ["sending"])

    def test_lost_connection_leaves_the_rest_pending(self):
        dialog = self.queue_bulk_mails(3)

        def send_then_disconnect(mail):
            self.transport.open_error = "login refused"

        self.transport.send = send_then_disconnect
        self.send_all(dialog)

        self.assertEqual(self.stored_statuses(), ["sent", "pending", "pending"])
        self.errors.assert_called_once()

    def test_rate_limit_ends_the_batch(self):
        dialog = self.queue_bulk_mails(5)
        self.transport.send_error = "too many mails"
        self.transport.send_exception = MailDeferred

        self.send_all(dialog)

        self.assertEqual(self.stored_statuses(), ["pending"] * 5)
        self.assertIn("postponed: 3", dialog.status_label.text())

    def test_unrelated_commit_does_not_open_the_outbox(self):
        self.exit_member()
        self.window.main_menu.commit_button.click()
        self.outbox().close_button.click()

        self.window.main_menu.commit_button.click()
        self.settle()

        dialogs = self.window.findChildren(MailOutboxDialog)
        self.assertFalse(any(d.isVisible() for d in dialogs))

    def test_bulk_recipients_follow_selection_and_filter(self):
        dialog = BulkMailDialog(parent=self.window.main_menu)
        dialog.selection_combo.setCurrentIndex(1)
        dialog.selection_combo.setCurrentIndex(0)
        self.assertEqual(dialog.member_table.model().rowCount(), 1)

        dialog.member_filter.lineEdit.setText("nobody")
        self.assertIn("1 hidden", dialog.count_label.text())

        self.questions.return_value = QMessageBox.StandardButton.No
        dialog.subject_edit.setText("News")
        dialog.body_edit.setPlainText("Hello")
        dialog.queue_button.click()
        self.settle()
        self.assertEqual(self.stored_statuses(), [])

    def test_outbox_requires_a_commit(self):
        self.exit_member()

        self.window.main_menu.mail_button.click()
        self.outbox()

        # The question was answered with yes
        self.questions.assert_called_once()
        self.assertEqual(self.stored_statuses(), ["pending"])

    def test_broken_template_does_not_prevent_saving(self):
        def break_template(session):
            setting = session.get_one(Setting, Setting.MAIL_TEMPLATE_EXIT)
            setting.value = '{"subject": "$nonsense", "body": "", "enabled": true}'
            session.commit()

        self.window.db_controller.run_sync(break_template)

        self.exit_member()

        self.warnings.assert_called_once()
        self.assertEqual(
            self.query(select(Member.exit_date))[0][0], datetime.date.today()
        )

    def test_settings_are_saved(self):
        dialog = MailSettingsDialog(parent=self.window.main_menu)
        dialog.host_edit.setText("smtp.example.org")
        dialog.club_name_edit.setText("Club")
        dialog.kind_combo.setCurrentIndex(1)
        dialog.subject_edit.setText("Bye $first_name")
        dialog.save_button.click()
        self.settle()

        self.assertEqual(
            self.window.db_controller.run_sync(
                lambda s: load_template(s, MailKind.EXIT).subject
            ),
            "Bye $first_name",
        )

    def test_bulk_mail_is_queued(self):
        dialog = BulkMailDialog(parent=self.window.main_menu)
        dialog.subject_edit.setText("News")
        dialog.body_edit.setPlainText("Hello $first_name")
        dialog.queue_button.click()
        self.settle()

        self.assertEqual(self.stored_statuses(), ["pending"])


if __name__ == "__main__":
    unittest.main()

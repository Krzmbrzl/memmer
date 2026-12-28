# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime
import unittest

from sqlalchemy.orm import Session as DBSession

from memmer import BasicFeeAdultsKey, BasicFeeTrainersKey, BasicFeeYouthsKey
from memmer.mail import MailTemplate, TemplateError
from memmer.orm import (
    FixedCost,
    Gender,
    MailKind,
    MailMessage,
    MailStatus,
    Member,
    Session,
)
from memmer.queries import (
    cancel_for_deleted_member,
    claim,
    finish_messages,
    list_messages,
    load_template,
    pending_count,
    purge_old,
    queue_bulk,
    record_result,
    save_template,
    sync_lifecycle_mails,
)
from memmer.utils.schema import upgrade_schema

from tests.db_backends import DatabaseTestCase

_EXIT = datetime.date(2030, 6, 30)


def _member(first_name="Ada", email="ada@example.org", **kwargs) -> Member:
    return Member(
        first_name=first_name,
        last_name="Test",
        birthday=datetime.date(1990, 1, 1),
        gender=Gender.Female,
        street="Street",
        street_number="1",
        postal_code="01067",
        city="Dresden",
        entry_date=datetime.date(2020, 1, 2),
        email_address=email,
        **kwargs,
    )


class TestOutboxSQLite(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        upgrade_schema(self.engine)
        self.session = DBSession(self.engine)
        self.addCleanup(self.session.close)
        self.session.add_all(
            [
                FixedCost(name=BasicFeeAdultsKey, cost=5),
                FixedCost(name=BasicFeeYouthsKey, cost=4),
                FixedCost(name=BasicFeeTrainersKey, cost=1),
            ]
        )
        self.session.commit()

    def enable(self, *kinds):
        for kind in kinds or (MailKind.ENTRY, MailKind.EXIT):
            template = load_template(self.session, kind)
            template.enabled = True
            save_template(self.session, kind, template)

    def add(self, member=None, **kwargs):
        member = member or _member(**kwargs)
        self.session.add(member)
        self.session.flush()
        sync_lifecycle_mails(self.session, member, True, None)
        return member

    def change(self, member, **changes):
        previous = member.exit_date
        for name, value in changes.items():
            setattr(member, name, value)
        self.session.flush()
        sync_lifecycle_mails(self.session, member, False, previous)

    def messages(self):
        return [(m.kind, m.status) for m in list_messages(self.session, True)]

    def test_nothing_is_queued_by_default(self):
        member = self.add()
        self.change(member, exit_date=_EXIT)

        self.assertEqual(self.messages(), [])

    def test_new_member_gets_an_entry_confirmation(self):
        self.enable()
        session = Session(name="Judo", membership_fee=1)
        member = _member()
        member.participating_sessions = [session]
        self.add(member)

        (message,) = list_messages(self.session)
        self.assertEqual(message.kind, "entry")
        self.assertEqual(message.recipient, "ada@example.org")
        self.assertIn("02.01.2020", message.body)
        self.assertIn("Judo", message.body)
        self.assertNotIn("$", message.body)

    def test_exit_date_changes(self):
        self.enable(MailKind.EXIT)
        member = self.add()
        self.change(member, exit_date=_EXIT)
        self.assertEqual(self.messages(), [("exit", "pending")])

        self.change(member, exit_date=datetime.date(2030, 7, 31))
        (message,) = list_messages(self.session)
        self.assertIn("31.07.2030", message.body)

        self.change(member, exit_date=None)
        self.assertEqual(self.messages(), [("exit", "cancelled")])

    def test_new_exit_confirmation_after_a_sent_one(self):
        self.enable(MailKind.EXIT)
        member = self.add()
        self.change(member, exit_date=_EXIT)
        (message,) = list_messages(self.session)
        claim(self.session, message.id)
        record_result(self.session, message.id)

        self.change(member, first_name="Augusta")
        self.assertEqual(self.messages(), [("exit", "sent")])

        self.change(member, exit_date=datetime.date(2030, 7, 31))
        self.assertEqual(self.messages(), [("exit", "sent"), ("exit", "pending")])

    def test_later_changes_are_taken_over(self):
        self.enable()
        member = self.add()
        self.change(member, email_address="new@example.org")

        (message,) = list_messages(self.session)
        self.assertEqual(message.recipient, "new@example.org")

    def test_failed_mail_is_retried_after_a_correction(self):
        self.enable()
        member = self.add()
        (message,) = list_messages(self.session)
        claim(self.session, message.id)
        record_result(self.session, message.id, error="No such user")

        self.change(member, city="Leipzig")
        self.assertEqual(self.messages(), [("entry", "failed")])

        self.change(member, email_address="new@example.org")
        self.assertEqual(self.messages(), [("entry", "pending")])

    def test_deleting_a_member_keeps_the_exit_confirmation(self):
        self.enable()
        member = self.add(exit_date=_EXIT)

        cancel_for_deleted_member(self.session, member.id)
        self.session.delete(member)
        self.session.commit()

        self.assertEqual(
            sorted(self.messages()), [("entry", "cancelled"), ("exit", "pending")]
        )

    def test_rollback_removes_queued_mails(self):
        self.enable()
        self.session.commit()
        self.add()

        self.session.rollback()

        self.assertEqual(self.messages(), [])

    def test_mail_can_only_be_claimed_once(self):
        self.enable()
        self.add()
        self.session.commit()
        (message,) = list_messages(self.session)

        self.assertIsNotNone(claim(self.session, message.id))
        self.session.commit()

        with DBSession(self.engine) as other:
            self.assertIsNone(claim(other, message.id))

    def test_member_without_address_cannot_be_claimed(self):
        self.enable()
        self.add(email=None)
        (message,) = list_messages(self.session)

        self.assertIsNone(claim(self.session, message.id))

        finish_messages(self.session, [message.id], MailStatus.HANDLED)
        self.assertEqual(pending_count(self.session), 0)

    def test_uncertain_mail_is_not_retried_by_itself(self):
        self.enable()
        self.add()
        (message,) = list_messages(self.session)
        claim(self.session, message.id)
        record_result(self.session, message.id, "timeout", MailStatus.SENDING)

        self.assertEqual(self.messages(), [("entry", "sending")])
        self.assertIsNone(claim(self.session, message.id))

        self.assertIsNotNone(claim(self.session, message.id, resend=True))

    def test_bulk_mail_is_merged_per_family_address(self):
        members = [_member("Ada"), _member("Bob"), _member("Cid", email=None)]
        self.session.add_all(members)
        self.session.flush()

        self.assertEqual(queue_bulk(self.session, members, "News", "Hello all"), 2)
        self.assertEqual(
            queue_bulk(self.session, members, "News", "Hello $first_name"), 3
        )

    def test_deleting_a_member_cancels_their_bulk_mails(self):
        ada, bob = _member("Ada"), _member("Bob")
        cid = _member("Cid", email="cid@example.org")
        self.session.add_all([ada, bob, cid])
        self.session.flush()
        # One mail for the shared address, one for Cid
        queue_bulk(self.session, [ada, bob, cid], "News", "Hello")

        def delete(member):
            cancel_for_deleted_member(self.session, member.id)
            self.session.delete(member)
            self.session.flush()
            return [status for _, status in self.messages()]

        self.assertEqual(delete(cid), ["pending", "cancelled"])
        self.assertEqual(delete(ada), ["pending", "cancelled"])
        self.assertEqual(delete(bob), ["cancelled", "cancelled"])

    def test_long_subject(self):
        member = _member()
        self.session.add(member)
        self.session.flush()

        queue_bulk(self.session, [member], "x" * 1000, "Hello")

        self.assertEqual(len(list_messages(self.session)[0].subject), 1000)

    def test_unclear_exit_mail_is_cancelled_with_the_exit(self):
        self.enable(MailKind.EXIT)
        member = self.add()
        self.change(member, exit_date=_EXIT)
        (message,) = list_messages(self.session)
        claim(self.session, message.id)

        self.change(member, exit_date=None)

        self.assertEqual(self.messages(), [("exit", "cancelled")])
        self.assertIsNone(claim(self.session, message.id, resend=True))
        # The sender finishing late still tells that it went out
        record_result(self.session, message.id)
        self.assertEqual(self.messages(), [("exit", "sent")])

    def test_mail_with_empty_subject_is_purged(self):
        member = _member()
        self.session.add(member)
        self.session.flush()
        queue_bulk(self.session, [member], "", "Hello")
        (message,) = list_messages(self.session)
        finish_messages(self.session, [message.id], MailStatus.CANCELLED)
        row = self.session.get_one(MailMessage, message.id, populate_existing=True)
        row.finished_at = datetime.datetime(2000, 1, 1)
        self.session.flush()

        purge_old(self.session)

        (purged,) = list_messages(self.session, True)
        self.assertEqual((purged.recipient, purged.body), (None, ""))

    def test_invalid_template_is_rejected(self):
        for body in ("$iban", "50 $"):
            with self.assertRaises(TemplateError):
                save_template(
                    self.session, MailKind.ENTRY, MailTemplate("Subject", body)
                )

    def test_old_contents_are_purged(self):
        self.enable()
        self.add()
        (message,) = list_messages(self.session)
        finish_messages(self.session, [message.id], MailStatus.CANCELLED)

        purge_old(self.session)
        self.assertNotEqual(list_messages(self.session, True)[0].body, "")

        row = self.session.get_one(MailMessage, message.id, populate_existing=True)
        row.finished_at = datetime.datetime(2000, 1, 1)
        self.session.flush()
        purge_old(self.session)

        (purged,) = list_messages(self.session, True)
        self.assertEqual((purged.recipient, purged.body), (None, ""))


class TestOutboxPostgreSQL(TestOutboxSQLite):
    backend = "postgresql"


class TestOutboxMySQL(TestOutboxSQLite):
    backend = "mysql"


if __name__ == "__main__":
    unittest.main()

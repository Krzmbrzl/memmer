# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import smtplib
import ssl
import unittest
from unittest import mock

from memmer.mail import (
    MailAccount,
    MailDeferred,
    MailError,
    MailRejected,
    MailUncertain,
    OutgoingMail,
    PasswordAuthenticator,
    Security,
    SmtpTransport,
    default_template,
    load_password,
    render,
)

_MAIL = OutgoingMail("ada@example.org", "Ada Lövelace", "Grüße", "Hello")


def _account(**kwargs):
    return MailAccount(
        host="mail.example.org", sender_address="club@example.org", **kwargs
    )


class TestSmtpTransport(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(smtplib, "SMTP")
        self.smtp = patcher.start()
        self.addCleanup(patcher.stop)
        self.connection = self.smtp.return_value
        self.connection.noop.return_value = (250, b"OK")

    def test_encrypts_before_logging_in(self):
        transport = SmtpTransport(_account(), PasswordAuthenticator("u", "p"))
        transport.send(_MAIL)

        names = [call[0] for call in self.connection.method_calls]
        self.assertLess(names.index("starttls"), names.index("login"))
        context = self.connection.starttls.call_args.kwargs["context"]
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)

    def test_message_headers(self):
        SmtpTransport(_account(sender_name="Club", reply_to="r@example.org")).send(
            _MAIL
        )

        message = self.connection.send_message.call_args.args[0]
        self.assertEqual(message["Subject"], "Grüße")
        self.assertEqual(message["From"], "Club <club@example.org>")
        self.assertEqual(message["Reply-To"], "r@example.org")
        self.assertTrue(message["Message-ID"].endswith("@example.org>"))
        self.assertIsNotNone(message["Date"])

    def test_plaintext_is_refused(self):
        with self.assertRaises(MailError):
            SmtpTransport(_account(security=Security.NONE))

    def test_server_without_starttls(self):
        self.connection.starttls.side_effect = smtplib.SMTPNotSupportedError()

        with self.assertRaises(MailError):
            SmtpTransport(_account(), PasswordAuthenticator("u", "p")).open()

        self.connection.login.assert_not_called()

    def test_refused_and_uncertain_mails(self):
        transport = SmtpTransport(_account())

        self.connection.send_message.side_effect = smtplib.SMTPRecipientsRefused({})
        with self.assertRaises(MailRejected):
            transport.send(_MAIL)

        self.connection.send_message.side_effect = TimeoutError()
        with self.assertRaises(MailUncertain):
            transport.send(_MAIL)

    def test_temporary_refusals_are_deferred(self):
        transport = SmtpTransport(_account())

        for error in (
            smtplib.SMTPSenderRefused(421, b"slow down", "club@example.org"),
            smtplib.SMTPDataError(451, b"later"),
            smtplib.SMTPRecipientsRefused({"a@example.org": (450, b"later")}),
        ):
            self.connection.send_message.side_effect = error
            with self.assertRaises(MailDeferred):
                transport.send(_MAIL)

        self.connection.send_message.side_effect = smtplib.SMTPDataError(554, b"no")
        with self.assertRaises(MailRejected) as context:
            transport.send(_MAIL)
        self.assertNotIsInstance(context.exception, MailDeferred)

    def test_header_injection_is_rejected(self):
        mail = OutgoingMail("a@example.org\nBcc: b@example.org", "A", "S", "B")

        with self.assertRaises(MailRejected):
            SmtpTransport(_account()).send(mail)

        self.connection.send_message.assert_not_called()


class TestDefaultsAndCredentials(unittest.TestCase):
    def test_shipped_templates_render(self):
        for language in ("de", "en", "fr"):
            for kind in ("entry", "exit"):
                template = default_template(kind, language)
                self.assertFalse(template.enabled)
                render(template.subject, {})
                render(template.body, {})

    def test_without_credential_store(self):
        with mock.patch.dict("sys.modules", {"keyring": None}):
            self.assertIsNone(load_password("host", "user"))


if __name__ == "__main__":
    unittest.main()

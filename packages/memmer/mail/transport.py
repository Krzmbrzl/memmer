# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""Delivery of single mails through an SMTP server"""

import smtplib
import ssl
from abc import ABC, abstractmethod
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from enum import Enum
from typing import Optional


class Security(str, Enum):
    STARTTLS = "starttls"
    TLS = "tls"
    # Only for testing against a local debug server
    NONE = "none"


@dataclass
class MailAccount:
    """How to reach the club's mail server. Shared by all users, so it must not
    contain any credentials."""

    host: str = ""
    port: int = 587
    security: Security = Security.STARTTLS
    sender_address: str = ""
    sender_name: str = ""
    reply_to: str = ""
    # Seconds between two mails, as providers limit the rate
    delay: float = 1.0

    @property
    def is_complete(self) -> bool:
        return bool(self.host and self.sender_address)


@dataclass
class OutgoingMail:
    recipient: str
    recipient_name: str
    subject: str
    body: str


class MailError(RuntimeError):
    pass


class MailRejected(MailError):
    """The mail has definitely not been sent"""


class MailDeferred(MailRejected):
    """Not sent for now, e.g. due to a rate limit. Worth trying again later."""


class MailUncertain(MailError):
    """The connection failed while sending, so the mail may be out"""


class Authenticator(ABC):
    @abstractmethod
    def authenticate(self, smtp: smtplib.SMTP) -> None: ...


class PasswordAuthenticator(Authenticator):
    def __init__(self, user: str, password: str):
        self.user = user
        self.password = password

    def authenticate(self, smtp: smtplib.SMTP) -> None:
        smtp.login(self.user, self.password)


class MailTransport(ABC):
    @abstractmethod
    def open(self) -> None:
        """Connects, if not already connected. Raises MailError."""

    @abstractmethod
    def send(self, mail: OutgoingMail) -> None:
        """Raises MailRejected (MailDeferred) or MailUncertain"""

    @abstractmethod
    def close(self) -> None: ...


def build_message(account: MailAccount, mail: OutgoingMail) -> EmailMessage:
    message = EmailMessage()
    message["From"] = formataddr((account.sender_name, account.sender_address))
    message["To"] = formataddr((mail.recipient_name, mail.recipient))
    if account.reply_to:
        message["Reply-To"] = account.reply_to
    message["Subject"] = mail.subject
    message["Date"] = formatdate(localtime=True)
    # Not the default domain, which would be this computer's name
    message["Message-ID"] = make_msgid(
        domain=account.sender_address.rpartition("@")[2] or "localhost"
    )
    message.set_content(mail.body)

    return message


def _is_temporary(error: smtplib.SMTPException) -> bool:
    """Whether the server answered with a 4xx code"""
    if isinstance(error, smtplib.SMTPRecipientsRefused):
        codes = [code for code, _ in error.recipients.values()]
    else:
        codes = [getattr(error, "smtp_code", 0)]

    return any(400 <= code < 500 for code in codes)


class SmtpTransport(MailTransport):
    def __init__(
        self,
        account: MailAccount,
        authenticator: Optional[Authenticator] = None,
        allow_plaintext: bool = False,
        timeout: float = 30,
    ):
        if account.security == Security.NONE and not allow_plaintext:
            raise MailError("Unencrypted connections are not allowed")

        self.account = account
        self.authenticator = authenticator
        self.timeout = timeout
        self.__smtp: Optional[smtplib.SMTP] = None

    def open(self) -> None:
        if self.__smtp is not None:
            try:
                if self.__smtp.noop()[0] == 250:
                    return
            except OSError:
                pass
            self.close()

        smtp: Optional[smtplib.SMTP] = None
        try:
            # Verifies the server's certificate and host name
            context = ssl.create_default_context()
            if self.account.security == Security.TLS:
                smtp = smtplib.SMTP_SSL(
                    self.account.host,
                    self.account.port,
                    timeout=self.timeout,
                    context=context,
                )
            else:
                smtp = smtplib.SMTP(
                    self.account.host, self.account.port, timeout=self.timeout
                )
                if self.account.security == Security.STARTTLS:
                    smtp.starttls(context=context)

            if self.authenticator is not None:
                self.authenticator.authenticate(smtp)
        except (OSError, ValueError) as error:
            # SMTPException is a subclass of OSError
            if smtp is not None:
                smtp.close()
            raise MailError(str(error)) from error

        self.__smtp = smtp

    def send(self, mail: OutgoingMail) -> None:
        try:
            self.open()
        except MailError as error:
            raise MailDeferred(str(error)) from error

        try:
            message = build_message(self.account, mail)
        except ValueError as error:
            raise MailRejected(str(error)) from error

        assert self.__smtp is not None
        try:
            self.__smtp.send_message(message)
        except (
            smtplib.SMTPRecipientsRefused,
            smtplib.SMTPSenderRefused,
            smtplib.SMTPDataError,
            smtplib.SMTPNotSupportedError,
        ) as error:
            problem = MailDeferred if _is_temporary(error) else MailRejected
            raise problem(str(error)) from error
        except ValueError as error:
            raise MailRejected(str(error)) from error
        except OSError as error:
            self.close()
            raise MailUncertain(str(error)) from error

    def close(self) -> None:
        if self.__smtp is None:
            return

        try:
            self.__smtp.quit()
        except OSError:
            self.__smtp.close()
        self.__smtp = None

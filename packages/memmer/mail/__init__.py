# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""Sending mails to members. Nothing in here depends on the GUI."""

from .templates import (
    PLACEHOLDERS,
    MailTemplate,
    TemplateError,
    default_template,
    render,
    validate_template,
)
from .transport import (
    Security,
    MailAccount,
    OutgoingMail,
    MailError,
    MailRejected,
    MailDeferred,
    MailUncertain,
    Authenticator,
    PasswordAuthenticator,
    MailTransport,
    SmtpTransport,
)
from .credentials import load_password, store_password

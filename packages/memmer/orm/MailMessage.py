# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from typing import Optional

import datetime
import enum

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from .Base import Base, MYSQL_DIALECTS
from .Member import Member


_long_string = String().with_variant(Text(), *MYSQL_DIALECTS)


class MailKind(str, enum.Enum):
    ENTRY = "entry"
    EXIT = "exit"
    BULK = "bulk"


class MailStatus(str, enum.Enum):
    PENDING = "pending"
    # Claimed by a client. If it stays like this, the mail may or may not be out
    SENDING = "sending"
    SENT = "sent"
    FAILED = "failed"
    CANCELLED = "cancelled"
    # Delivered by other means, e.g. as a letter
    HANDLED = "handled"


class MailMessage(Base):
    """A mail in the outbox (or a record of one that has left it)"""

    __tablename__ = "mail_messages"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    kind: Mapped[str]
    # Mails outlive their member, e.g. an exit confirmation
    member_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey(Member.id, onupdate="CASCADE", ondelete="SET NULL")
    )
    recipient: Mapped[Optional[str]]
    # Long names and e.g. $sessions in a subject don't fit into VARCHAR(255)
    recipient_name: Mapped[str] = mapped_column(_long_string)
    subject: Mapped[str] = mapped_column(_long_string)
    body: Mapped[str] = mapped_column(_long_string)
    status: Mapped[str]
    batch_id: Mapped[Optional[str]]
    created_at: Mapped[datetime.datetime]
    # When the mail was sent, cancelled or marked as handled
    finished_at: Mapped[Optional[datetime.datetime]]
    error: Mapped[Optional[str]] = mapped_column(_long_string)

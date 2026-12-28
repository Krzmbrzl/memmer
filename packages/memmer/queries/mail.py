# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""The mail outbox. None of these functions commit."""

import datetime
import json
import uuid
from dataclasses import asdict, dataclass
from typing import List, Optional, Sequence

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from memmer.mail import (
    MailAccount,
    MailTemplate,
    OutgoingMail,
    Security,
    default_template,
    render,
    validate_template,
)
from memmer.orm import MailKind, MailMessage, MailStatus, Member, Setting
from memmer.queries.fees import evaluate_monthly_fee

_TEMPLATE_SETTINGS = {
    MailKind.ENTRY: Setting.MAIL_TEMPLATE_ENTRY,
    MailKind.EXIT: Setting.MAIL_TEMPLATE_EXIT,
}

# Not (yet) delivered, and nobody is working on them
_OPEN = (MailStatus.PENDING.value, MailStatus.FAILED.value)
_UNFINISHED = _OPEN + (MailStatus.SENDING.value,)

# Set in Session.info when a change of a member has prepared mails
mails_prepared_key = "memmer_mails_prepared"


@dataclass
class MessageInfo:
    """A mail_messages row, detached from the database"""

    id: int
    kind: str
    recipient: Optional[str]
    recipient_name: str
    subject: str
    body: str
    status: str
    created_at: datetime.datetime
    error: Optional[str]


def _now() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC).replace(tzinfo=None)


def load_setting(session: Session, name: str) -> Optional[str]:
    return session.scalars(
        select(Setting.value).where(Setting.name == name)
    ).one_or_none()


def save_setting(session: Session, name: str, value: str) -> None:
    setting = session.get(Setting, name)
    if setting is None:
        session.add(Setting(name=name, value=value))
    else:
        setting.value = value


def mail_language(session: Session) -> str:
    return load_setting(session, Setting.MEMBER_FACING_LANGUAGE) or "de"


def load_template(session: Session, kind: MailKind) -> MailTemplate:
    """The stored template, or the (disabled) default one"""
    stored = load_setting(session, _TEMPLATE_SETTINGS[kind])
    if stored is None:
        return default_template(kind.value, mail_language(session))

    return MailTemplate(**json.loads(stored))


def save_template(session: Session, kind: MailKind, template: MailTemplate) -> None:
    validate_template(template.subject)
    validate_template(template.body)
    save_setting(session, _TEMPLATE_SETTINGS[kind], json.dumps(asdict(template)))


def load_account(session: Session) -> MailAccount:
    stored = load_setting(session, Setting.MAIL_ACCOUNT)
    if stored is None:
        return MailAccount()

    values = json.loads(stored)
    values["security"] = Security(values["security"])
    return MailAccount(**values)


def save_account(session: Session, account: MailAccount) -> None:
    save_setting(session, Setting.MAIL_ACCOUNT, json.dumps(asdict(account)))


def format_date(date: Optional[datetime.date], language: str) -> str:
    if date is None:
        return ""

    return date.strftime("%d.%m.%Y") if language.startswith("de") else date.isoformat()


def _member_values(session: Session, member: Member, placeholders: str) -> dict:
    language = mail_language(session)

    values = {
        "first_name": member.first_name,
        "last_name": member.last_name,
        "entry_date": format_date(member.entry_date, language),
        "exit_date": format_date(member.exit_date, language),
        "sessions": ", ".join(sorted(s.name for s in member.participating_sessions)),
        "club_name": load_setting(session, Setting.CLUB_NAME) or "",
        "contact_person": load_setting(session, Setting.CLUB_CONTACT_PERSON) or "",
    }

    # Needs the fee settings, so only computed if asked for
    if "monthly_fee" in placeholders:
        fee = evaluate_monthly_fee(
            session,
            member,
            target_date=max(member.entry_date, datetime.date.today()),
        ).total
        values["monthly_fee"] = (
            f"{fee:.2f} €".replace(".", ",")
            if language.startswith("de")
            else f"{fee:.2f} EUR"
        )

    return values


def _render_into(
    session: Session, message: MailMessage, member: Member, template: MailTemplate
) -> None:
    values = _member_values(session, member, template.subject + template.body)

    message.recipient = member.email_address
    message.recipient_name = f"{member.first_name} {member.last_name}"
    # A subject is a single line
    message.subject = " ".join(render(template.subject, values).split())
    message.body = render(template.body, values)


def _finish(message: MailMessage, status: MailStatus) -> None:
    message.status = status.value
    message.finished_at = _now()


def _messages_of(session: Session, member_id: int) -> List[MailMessage]:
    return list(
        session.scalars(
            select(MailMessage).where(
                MailMessage.member_id == member_id, MailMessage.status.in_(_OPEN)
            )
        )
    )


def sync_lifecycle_mails(
    session: Session,
    member: Member,
    created: bool,
    previous_exit_date: Optional[datetime.date],
) -> None:
    """Brings the member's entry and exit confirmations in line with a change of
    the member, which must have been flushed already"""
    waiting = {
        MailKind(message.kind): message
        for message in _messages_of(session, member.id)
        if message.kind != MailKind.BULK.value
    }

    exit_changed = not created and previous_exit_date != member.exit_date
    if exit_changed:
        # An unclear confirmation of the old date mustn't be sent again
        session.execute(
            update(MailMessage)
            .where(
                MailMessage.member_id == member.id,
                MailMessage.kind == MailKind.EXIT.value,
                MailMessage.status == MailStatus.SENDING.value,
            )
            .values(status=MailStatus.CANCELLED.value, finished_at=_now())
        )

    due = []
    if created:
        due.append(MailKind.ENTRY)

    if created or exit_changed:
        if member.exit_date is not None:
            due.append(MailKind.EXIT)
        elif MailKind.EXIT in waiting:
            _finish(waiting.pop(MailKind.EXIT), MailStatus.CANCELLED)

    for kind in (MailKind.ENTRY, MailKind.EXIT):
        message = waiting.get(kind)
        if message is None:
            if kind not in due:
                continue

        template = load_template(session, kind)

        if message is None:
            if not template.enabled:
                continue
            message = MailMessage(
                kind=kind.value,
                member_id=member.id,
                status=MailStatus.PENDING.value,
                created_at=_now(),
            )
            _render_into(session, message, member, template)
            session.add(message)
            session.info[mails_prepared_key] = True
        else:
            previous = (message.recipient, message.subject, message.body)
            _render_into(session, message, member, template)
            # A failed mail gets another chance if something about it changed
            if (
                kind in due
                or (message.recipient, message.subject, message.body) != previous
            ):
                message.status = MailStatus.PENDING.value
                message.error = None
                session.info[mails_prepared_key] = True

    session.flush()


def cancel_for_deleted_member(session: Session, member_id: int) -> None:
    """To be called before deleting a member. Only exit confirmations stay."""
    for message in session.scalars(
        select(MailMessage).where(
            MailMessage.member_id == member_id,
            MailMessage.kind != MailKind.EXIT.value,
            MailMessage.status.in_(_UNFINISHED),
        )
    ):
        _finish(message, MailStatus.CANCELLED)

    # Mails merged for a shared address belong to no single member. They are
    # cancelled with the last member using that address.
    address = session.scalars(
        select(Member.email_address).where(Member.id == member_id)
    ).one_or_none()
    if address is not None:
        others = session.scalars(
            select(func.count(Member.id)).where(
                Member.id != member_id,
                func.lower(Member.email_address) == address.lower(),
            )
        ).one()
        if not others:
            for message in session.scalars(
                select(MailMessage).where(
                    MailMessage.member_id.is_(None),
                    MailMessage.kind == MailKind.BULK.value,
                    func.lower(MailMessage.recipient) == address.lower(),
                    MailMessage.status.in_(_UNFINISHED),
                )
            ):
                _finish(message, MailStatus.CANCELLED)

    session.flush()


def queue_bulk(
    session: Session, members: Sequence[Member], subject: str, body: str
) -> int:
    """Queues one mail per member, merging identical ones to a shared address.
    Returns the number of queued mails."""
    template = MailTemplate(subject=subject, body=body)
    batch_id = uuid.uuid4().hex
    queued: dict = {}
    count = 0

    for member in members:
        message = MailMessage(
            kind=MailKind.BULK.value,
            member_id=member.id,
            status=MailStatus.PENDING.value,
            batch_id=batch_id,
            created_at=_now(),
        )
        _render_into(session, message, member, template)

        if message.recipient is not None:
            key = (message.recipient.casefold(), message.subject, message.body)
            if key in queued:
                queued[key].member_id = None
                queued[key].recipient_name = ""
                continue
            queued[key] = message

        session.add(message)
        count += 1

    session.flush()
    return count


def list_messages(
    session: Session, include_finished: bool = False
) -> List[MessageInfo]:
    query = select(MailMessage).order_by(MailMessage.created_at, MailMessage.id)
    if not include_finished:
        query = query.where(MailMessage.status.in_(_UNFINISHED))

    return [
        MessageInfo(
            id=m.id,
            kind=m.kind,
            recipient=m.recipient,
            recipient_name=m.recipient_name,
            subject=m.subject,
            body=m.body,
            status=m.status,
            created_at=m.created_at,
            error=m.error,
        )
        for m in session.scalars(query)
    ]


def pending_count(session: Session) -> int:
    return session.scalars(
        select(func.count(MailMessage.id)).where(MailMessage.status.in_(_UNFINISHED))
    ).one()


def claim(
    session: Session, message_id: int, resend: bool = False
) -> Optional[OutgoingMail]:
    """Marks the mail as being sent, unless it isn't up for sending (anymore).
    The caller has to commit before actually sending it. ``resend`` includes
    mails that may have been sent already, which needs the user's consent."""
    result = session.execute(
        update(MailMessage)
        .where(
            MailMessage.id == message_id,
            MailMessage.status.in_(_UNFINISHED if resend else _OPEN),
            MailMessage.recipient.is_not(None),
        )
        .values(status=MailStatus.SENDING.value, error=None)
    )
    if result.rowcount != 1:
        return None

    message = session.get_one(MailMessage, message_id, populate_existing=True)
    assert message.recipient is not None

    return OutgoingMail(
        recipient=message.recipient,
        recipient_name=message.recipient_name,
        subject=message.subject,
        body=message.body,
    )


def record_result(
    session: Session,
    message_id: int,
    error: Optional[str] = None,
    status: MailStatus = MailStatus.FAILED,
) -> None:
    """Stores the outcome of sending a claimed mail. ``status`` is what an
    unsuccessful one is left in."""
    expected = [MailStatus.SENDING.value]
    if error is None:
        values = dict(status=MailStatus.SENT.value, finished_at=_now(), error=None)
        # That it went out counts, even if it got cancelled in the meantime
        expected.append(MailStatus.CANCELLED.value)
    else:
        values = dict(status=status.value, error=error)

    session.execute(
        update(MailMessage)
        .where(MailMessage.id == message_id, MailMessage.status.in_(expected))
        .values(**values)
    )


def finish_messages(
    session: Session, message_ids: Sequence[int], status: MailStatus
) -> None:
    """Cancels mails or marks them as handled"""
    assert status in (MailStatus.CANCELLED, MailStatus.HANDLED)
    session.execute(
        update(MailMessage)
        .where(MailMessage.id.in_(message_ids), MailMessage.status.in_(_UNFINISHED))
        .values(status=status.value, finished_at=_now())
    )


def purge_old(session: Session, days: int = 90) -> None:
    """Removes the contents of mails that have been finished for a while"""
    session.execute(
        update(MailMessage)
        .where(
            MailMessage.finished_at < _now() - datetime.timedelta(days=days),
            or_(
                MailMessage.recipient.is_not(None),
                MailMessage.recipient_name != "",
                MailMessage.subject != "",
                MailMessage.body != "",
                MailMessage.error.is_not(None),
            ),
        )
        .values(recipient=None, recipient_name="", subject="", body="", error=None)
    )

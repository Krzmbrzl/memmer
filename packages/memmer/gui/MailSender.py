# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import threading
from dataclasses import dataclass
from typing import Any, Callable, Collection, Optional, Sequence

from PySide6.QtCore import QObject, Signal

from memmer.mail import (
    MailDeferred,
    MailError,
    MailRejected,
    MailTransport,
    OutgoingMail,
)
from memmer.orm import MailStatus
from memmer.queries import claim, record_result
from memmer.utils import has_uncommitted_changes


# After this many postponed mails in a row, the server is likely limiting us
_MAX_DEFERRALS = 3


class PendingChangesError(RuntimeError):
    """The mail bookkeeping commits, which must not take other changes with it"""


def commit_own_changes(fn: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """A database task that commits what ``fn(session)`` changes, and only that"""

    def task(session):
        assert session is not None
        if has_uncommitted_changes(session):
            raise PendingChangesError("There are uncommitted changes")

        try:
            result = fn(session)
            session.commit()
        except BaseException:
            session.rollback()
            raise

        return result

    return task


@dataclass
class SendReport:
    sent: int = 0
    failed: int = 0
    uncertain: int = 0
    deferred: int = 0
    # Why sending was aborted
    error: Optional[str] = None


class MailSender(QObject):
    """Sends mails on a thread of its own, keeping the outbox up to date through
    the database controller"""

    # (processed, total)
    progress = Signal(int, int)
    finished = Signal(object)

    def __init__(self, controller, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.__controller = controller
        self.__cancelled = threading.Event()

    def send(
        self,
        transport: MailTransport,
        message_ids: Sequence[int],
        delay: float,
        resend_ids: Collection[int] = (),
    ) -> None:
        """``resend_ids`` are those that may have been sent already"""

        def work(report: SendReport) -> None:
            deferrals = 0
            for index, message_id in enumerate(message_ids):
                if index > 0:
                    self.__cancelled.wait(delay)
                if self.__cancelled.is_set():
                    break

                # Reconnects if needed. Failing to do so ends the batch and
                # leaves the remaining mails as they are.
                transport.open()

                problem = self.__send_one(
                    transport, message_id, message_id in resend_ids, report
                )
                self.progress.emit(index + 1, len(message_ids))

                deferrals = deferrals + 1 if problem is not None else 0
                if deferrals >= _MAX_DEFERRALS:
                    report.error = problem
                    break

        self.__start(transport, work)

    def send_test(self, transport: MailTransport, mail: OutgoingMail) -> None:
        """Sends a mail that isn't part of the outbox"""

        def work(report: SendReport) -> None:
            transport.send(mail)
            report.sent += 1

        self.__start(transport, work)

    def cancel(self) -> None:
        """Stops after the current mail"""
        self.__cancelled.set()

    def __start(
        self, transport: MailTransport, work: Callable[[SendReport], None]
    ) -> None:
        self.__cancelled.clear()

        def run():
            report = SendReport()
            try:
                # Before claiming anything, so that e.g. a wrong password leaves
                # all mails as they are
                transport.open()
                work(report)
            except Exception as error:  # noqa: BLE001 - reported to the user
                report.error = str(error)
            finally:
                transport.close()
                self.finished.emit(report)

        threading.Thread(target=run, name="memmer-mail", daemon=True).start()

    def __database(self, fn: Callable[[Any], Any]) -> Any:
        return self.__controller.submit(
            commit_own_changes(fn),
            # Errors are raised here, and reported through the report
            on_error=lambda _: None,
        ).result()

    def __send_one(
        self,
        transport: MailTransport,
        message_id: int,
        resend: bool,
        report: SendReport,
    ) -> Optional[str]:
        """Returns why the mail was postponed, if it was"""
        mail = self.__database(lambda session: claim(session, message_id, resend))
        if mail is None:
            # Taken care of by someone else, or without an address
            return None

        error: Optional[str] = None
        deferred: Optional[str] = None
        status = MailStatus.FAILED
        try:
            transport.send(mail)
            report.sent += 1
        except MailDeferred as problem:
            error = deferred = str(problem)
            status = MailStatus.PENDING
            report.deferred += 1
        except MailRejected as problem:
            error = str(problem)
            report.failed += 1
        except MailError as problem:
            error = str(problem)
            status = MailStatus.SENDING
            report.uncertain += 1

        # An earlier attempt may still have gone through
        if resend:
            status = MailStatus.SENDING

        self.__database(
            lambda session: record_result(session, message_id, error, status)
        )

        return deferred

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from typing import Any, Callable, Optional, Tuple

import queue
import threading
from concurrent.futures import Future

from sqlalchemy.orm import Session

from .session import has_uncommitted_changes, uncommitted_changes_key

# Sentinel that makes the worker loop exit
_SHUTDOWN = object()


class ChangesDiscardedError(RuntimeError):
    """A task failed in a way that lost earlier, uncommitted changes"""


def _has_changes(session: Any) -> bool:
    return (
        isinstance(session, Session)
        and uncommitted_changes_key in session.info
        and has_uncommitted_changes(session)
    )


def _roll_back_if_broken(session: Any) -> None:
    """Rolls back a transaction that can't be used anymore, e.g. after a failed
    flush (or, on PostgreSQL, any failed statement)"""
    if not isinstance(session, Session) or not session.in_transaction():
        return

    if session.is_active:
        try:
            session.connection().exec_driver_sql("SELECT 1")
            return
        except Exception:  # noqa: BLE001 - that's what is being tested
            pass

    session.rollback()


class DatabaseThread:
    """Owns a SQLAlchemy ``Session`` and runs every access to it on one thread.

    SQLAlchemy sessions (and the ORM objects bound to them) must not be used
    from multiple threads concurrently. This class confines a single session to
    one dedicated worker thread and serializes all operations through a queue,
    so callers from any thread can submit work via :meth:`submit` without ever
    touching the session themselves.

    The session is created and torn down on the worker thread as well (see
    :meth:`establish`/:meth:`teardown`), so it is never handed across threads.
    """

    def __init__(self):
        self.__session: Optional[Session] = None
        self.__tunnel: Any = None
        self.__queue: "queue.Queue" = queue.Queue()
        self.__thread = threading.Thread(
            target=self.__run, name="memmer-db", daemon=True
        )
        self.__thread.start()

    def submit(self, fn: Callable[[Optional[Session]], Any]) -> "Future":
        """Schedules ``fn(session)`` to run on the DB thread.

        Returns a ``Future`` that resolves with ``fn``'s result or the
        exception it raised. ``session`` is ``None`` until :meth:`establish`
        has completed."""
        future: "Future" = Future()
        self.__queue.put((fn, future))
        return future

    def establish(self, connector: Callable[[], Tuple[Session, Any]]) -> "Future":
        """Runs ``connector()`` on the DB thread and adopts its session/tunnel.

        ``connector`` returns ``(session, tunnel)``; both are created on and
        remain owned by the worker thread."""

        def task(_: Optional[Session]) -> None:
            session, tunnel = connector()
            self.__session = session
            self.__tunnel = tunnel

        return self.submit(task)

    def teardown(self, commit: bool) -> "Future":
        """Commits or rolls back, closes the session and stops the tunnel."""

        def task(session: Optional[Session]) -> None:
            if session is not None:
                if commit:
                    session.commit()
                else:
                    session.rollback()
                session.close()
                if isinstance(session, Session):
                    # Closing only returns the connection to the engine's pool
                    session.get_bind().engine.dispose()
            if self.__tunnel is not None:
                self.__tunnel.stop()
            self.__session = None
            self.__tunnel = None

        return self.submit(task)

    def shutdown(self, wait: bool = True) -> None:
        """Stops the worker thread. Pending tasks already queued still run."""
        self.__queue.put(_SHUTDOWN)
        if wait:
            self.__thread.join()

    def __run(self) -> None:
        while True:
            item = self.__queue.get()
            if item is _SHUTDOWN:
                break

            fn, future = item
            if not future.set_running_or_notify_cancel():
                continue

            had_changes = False
            try:
                had_changes = _has_changes(self.__session)
                result = fn(self.__session)
            except Exception as exc:  # noqa: BLE001 - propagated via the future
                future.set_exception(self.__recover(exc, had_changes))
            else:
                future.set_result(result)

    def __recover(self, exc: Exception, had_changes: bool) -> Exception:
        """Makes the session usable again after ``exc``. Returns the exception to
        report."""
        try:
            _roll_back_if_broken(self.__session)
            discarded = had_changes and not _has_changes(self.__session)
        except Exception:  # noqa: BLE001 - e.g. the connection is gone
            return exc

        if not discarded:
            return exc

        error = ChangesDiscardedError(
            f"{exc}\n\nAll uncommitted changes had to be discarded."
        )
        error.__cause__ = exc
        return error

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from contextlib import contextmanager

from sqlalchemy.orm import Session, SessionTransaction
from sqlalchemy import event

uncommitted_changes_key = "memmer_has_uncommitted_changes"


def on_transaction_end(session: Session, transaction: SessionTransaction):
    # Savepoints and flushes end nested transactions, which persists nothing
    if transaction.parent is None:
        session.info[uncommitted_changes_key] = False


def on_flush(session: Session, *_):
    session.info[uncommitted_changes_key] = True


def register_session_for_uncommitted_state_tracking(session: Session):
    event.listen(session, "after_transaction_end", on_transaction_end)
    event.listen(session, "after_flush_postexec", on_flush)

    session.info[uncommitted_changes_key] = False


@contextmanager
def atomic(session: Session):
    """Makes the enclosed changes all or nothing: a failure only undoes these,
    not earlier uncommitted ones"""
    connection = session.connection()
    if connection.dialect.name == "sqlite" and not getattr(
        connection.connection.dbapi_connection, "in_transaction"
    ):
        # pysqlite only opens a transaction before changing data. Without one,
        # releasing the savepoint would commit.
        connection.exec_driver_sql("BEGIN")

    had_changes = session.info.get(uncommitted_changes_key)
    try:
        with session.begin_nested():
            yield
    except BaseException:
        session.info[uncommitted_changes_key] = had_changes
        raise


def has_uncommitted_changes(session: Session) -> bool:
    assert (
        uncommitted_changes_key in session.info
    ), "Called on session that wasn't registered for tracking"

    return (
        # Whether any changes have already been flushed to the DB since the last commit
        session.info[uncommitted_changes_key]
        # Whether there are any pending changes that the DB doesn't yet know about
        # (they haven't been flushed)
        or any(session.new)
        or any(session.deleted)
        or any([x for x in session.dirty if session.is_modified(x)])
    )

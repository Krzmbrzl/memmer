# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import unittest

from memmer.orm import Base
from memmer.queries import get_relatives, set_relatives
from memmer.utils.session import (
    has_uncommitted_changes,
    register_session_for_uncommitted_state_tracking,
)
from sqlalchemy.orm import Session

from tests.db_backends import DatabaseTestCase
from tests.gui_case import new_member


class TestSetRelativesSQLite(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        self.addCleanup(self.session.close)
        register_session_for_uncommitted_state_tracking(self.session)

        self.members = [new_member(name) for name in "ABCDE"]
        self.session.add_all(self.members)
        self.session.commit()

    def set(self, member: str, *relatives: str):
        by_name = {m.first_name: m for m in self.members}
        set_relatives(self.session, by_name[member], [by_name[r] for r in relatives])
        self.session.flush()

    def assert_families(self, *families: str):
        """Members are related to exactly the others of their family"""
        for member in self.members:
            expected = next(
                (f for f in families if member.first_name in f), member.first_name
            )
            actual = {m.first_name for m in get_relatives(self.session, member)}
            self.assertEqual(
                actual, set(expected) - {member.first_name}, member.first_name
            )

    def test_relatives_of_relatives_are_included(self):
        self.set("A", "B")
        self.set("C", "D")

        self.set("A", "B", "C")

        self.assert_families("ABCD")

    def test_removing_one_of_several(self):
        self.set("A", "B", "C", "D")

        self.set("A", "B", "D")

        self.assert_families("ABD")

    def test_removed_ones_stay_related_to_each_other(self):
        self.set("A", "B", "C", "D")

        self.set("A", "B")

        self.assert_families("AB", "CD")

    def test_removal_alone_counts_as_a_change(self):
        self.set("A", "B")
        self.session.commit()

        self.set("A")

        self.assertTrue(has_uncommitted_changes(self.session))
        self.assert_families()


class TestSetRelativesPostgreSQL(TestSetRelativesSQLite):
    backend = "postgresql"


class TestSetRelativesMySQL(TestSetRelativesSQLite):
    backend = "mysql"


if __name__ == "__main__":
    unittest.main()

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime
import os
import unittest
from decimal import Decimal

from sqlalchemy.orm import Session

from memmer.orm import Base, FixedCost, Gender, Member, OneTimeFee, Setting, Tally

from tests.db_backends import DatabaseTestCase


class TestStorageSQLite(DatabaseTestCase):
    """Values must survive a round trip on every backend"""

    def test_values_are_stored_completely(self):
        Base.metadata.create_all(self.engine)

        long_text = "x" * 5000
        # Stays large when compressed
        contents = os.urandom(150_000).hex()

        with Session(self.engine) as session:
            tally = Tally(
                creation_time=datetime.datetime(2026, 1, 2, 3, 4, 5),
                collection_date=datetime.date(2026, 1, 9),
                total_amount=Decimal("1234.56"),
            )
            tally.contents = contents
            session.add_all(
                [
                    tally,
                    Setting(name=Setting.MEMBER_LIST_TEMPLATES, value=long_text),
                    FixedCost(name="cents", cost=Decimal("4.75")),
                ]
            )
            session.commit()
            session.expire_all()

            self.assertEqual(tally.contents, contents)
            self.assertEqual(tally.total_amount, Decimal("1234.56"))
            setting = session.get_one(Setting, Setting.MEMBER_LIST_TEMPLATES)
            self.assertEqual(setting.value, long_text)
            self.assertEqual(session.query(FixedCost).one().cost, Decimal("4.75"))

    def test_member_with_loaded_one_time_fees_can_be_deleted(self):
        Base.metadata.create_all(self.engine)

        with Session(self.engine) as session:
            member = Member(
                first_name="Ada",
                last_name="Lovelace",
                birthday=datetime.date(1990, 1, 1),
                gender=Gender.Female,
                street="Street",
                street_number="1",
                postal_code="01067",
                city="Dresden",
            )
            member.one_time_fees = [OneTimeFee(reason="Shirt", amount=Decimal(20))]
            session.add(member)
            session.flush()

            session.delete(member)
            session.flush()

            self.assertEqual(session.query(OneTimeFee).count(), 0)


class TestStoragePostgreSQL(TestStorageSQLite):
    backend = "postgresql"


class TestStorageMySQL(TestStorageSQLite):
    backend = "mysql"


if __name__ == "__main__":
    unittest.main()

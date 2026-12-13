# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime
import unittest
from decimal import Decimal

from sqlalchemy.orm import Session as DBSession

from memmer import BasicFeeAdultsKey, BasicFeeYouthsKey, HourlyFeeKey
from memmer.orm import Base, FixedCost, Gender, Member, Session
from memmer.queries import (
    compute_monthly_fee,
    default_discount_rules,
    get_session_fee,
    make_relation,
)

from tests.db_backends import DatabaseTestCase

# Participations start today by default
TODAY = datetime.date.today()


def _member(name: str, birth_year: int) -> Member:
    return Member(
        first_name=name,
        last_name="Test",
        birthday=datetime.date(birth_year, 1, 1),
        gender=Gender.Diverse,
        street="Street",
        street_number="1",
        postal_code="01067",
        city="Dresden",
        entry_date=datetime.date(2020, 1, 1),
    )


class TestHourlyFeesSQLite(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        Base.metadata.create_all(self.engine)
        self.session = DBSession(self.engine)
        self.addCleanup(self.session.close)

        self.session.add_all(
            [
                FixedCost(name=BasicFeeAdultsKey, cost=Decimal(5)),
                FixedCost(name=BasicFeeYouthsKey, cost=Decimal(4)),
                FixedCost(name=HourlyFeeKey, cost=Decimal("10")),
            ]
        )
        self.session.add_all(default_discount_rules())
        self.adult = _member("Adult", 1990)
        self.session.add(self.adult)
        self.session.commit()

    def fee(self, member: Member) -> Decimal:
        self.session.commit()
        return compute_monthly_fee(self.session, member, target_date=TODAY)

    def participate(self, member: Member, **kwargs):
        course = Session(**kwargs)
        course.members = [member]
        self.session.add(course)

    def test_session_fee(self):
        fixed = Session(name="fixed", membership_fee=Decimal("16"))
        hourly = Session(name="hourly", duration=Decimal("1.5"))

        self.assertEqual(get_session_fee(self.session, fixed), Decimal(16))
        self.assertEqual(get_session_fee(self.session, hourly), Decimal(15))

    def test_session_fee_is_rounded_to_cents(self):
        self.session.query(FixedCost).filter_by(name=HourlyFeeKey).one().cost = Decimal(
            "10.02"
        )
        hourly = Session(name="hourly", duration=Decimal("0.25"))

        # 2.505
        self.assertEqual(get_session_fee(self.session, hourly), Decimal("2.51"))

    def test_hourly_session(self):
        self.participate(self.adult, name="hourly", duration=Decimal("1.5"))

        self.assertEqual(self.fee(self.adult), Decimal(5 + 15))

    def test_cheaper_hourly_session_is_the_reduced_one(self):
        self.participate(self.adult, name="fixed", membership_fee=Decimal(20))
        self.participate(self.adult, name="hourly", duration=Decimal("1.5"))

        self.assertEqual(self.fee(self.adult), Decimal("36.25"))  # 5 + 20 + 75% * 15

    def test_expensive_hourly_session_is_the_full_one(self):
        self.participate(self.adult, name="fixed", membership_fee=Decimal(16))
        self.participate(self.adult, name="hourly", duration=Decimal(2))

        self.assertEqual(self.fee(self.adult), Decimal(37))  # 5 + 20 + 75% * 16

    def test_hourly_session_gets_sibling_discount(self):
        older, younger = _member("Older", 2012), _member("Younger", 2015)
        self.session.add_all([older, younger])
        self.participate(older, name="long", duration=Decimal(2))
        self.participate(younger, name="short", duration=Decimal(1))
        self.session.commit()
        make_relation(self.session, older, younger)
        for member in (older, younger):
            member.relatives = []  # type: ignore

        self.assertEqual(self.fee(older), Decimal(24))  # 4 + 20
        self.assertEqual(self.fee(younger), Decimal(7))  # 50% * (4 + 10)


class TestHourlyFeesPostgreSQL(TestHourlyFeesSQLite):
    backend = "postgresql"


class TestHourlyFeesMySQL(TestHourlyFeesSQLite):
    backend = "mysql"


if __name__ == "__main__":
    unittest.main()

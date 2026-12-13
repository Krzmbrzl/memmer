#!/usr/bin/env python3

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime
import unittest
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import Session as DBSession

from memmer import BasicFeeAdultsKey
from memmer.orm import Base, FixedCost, Gender, Member, OneTimeFee
from memmer.queries import Rule, parse_percentages, preview_rule_changes
from memmer.utils.time import collection_date_for, suggested_collection_month

DATE = datetime.date(2030, 6, 3)


def member(name: str, birth_year: int = 1990, **kwargs) -> Member:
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
        **kwargs,
    )


def with_mandate(name: str, birth_year: int = 1990) -> Member:
    return member(
        name,
        birth_year,
        sepa_mandate_date=datetime.date(2020, 1, 1),
        iban="DE02700100800030876808",
        bic="PBNKDEFF",
        account_owner=name,
    )


class TestFeePreview(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.db = DBSession(engine)
        self.addCleanup(self.db.close)

        young = with_mandate("Young", 2000)
        young.one_time_fees = [OneTimeFee(reason="Shirt", amount=Decimal(20))]
        self.db.add_all(
            [
                FixedCost(name=BasicFeeAdultsKey, cost=Decimal(10)),
                young,
                with_mandate("Old", 1950),
                member("Cash", 1950),
            ]
        )
        self.db.commit()

    def preview(self, old, new):
        return preview_rule_changes(self.db, old, new, DATE)

    def test_no_change(self):
        preview = self.preview([], [])

        self.assertEqual((preview.total_before, preview.total_after), (20, 20))
        self.assertEqual(preview.members, [])
        self.assertEqual(preview.total_undiscounted, 20)

    def test_affected_members(self):
        seniors = Rule("Seniors", parse_percentages("50"), min_age=65)

        preview = self.preview([], [seniors])

        # Members without a mandate are listed, but not part of the total
        self.assertEqual((preview.total_before, preview.total_after), (20, 15))
        self.assertEqual(
            [
                (c.name, c.before, c.after, c.rules_after, c.collected)
                for c in preview.changes
            ],
            [
                ("Test, Cash", 10, 5, ["Seniors"], False),
                ("Test, Old", 10, 5, ["Seniors"], True),
            ],
        )
        self.assertEqual((preview.paying_more, preview.paying_less), (0, 2))

        self.assertEqual((preview.discounted_before, preview.discounted_after), (0, 2))

        unchanged = self.preview([seniors], [seniors])
        self.assertEqual(unchanged.changes, [])
        self.assertEqual(
            [(m.name, m.undiscounted, m.after) for m in unchanged.members],
            [("Test, Cash", 10, 5), ("Test, Old", 10, 5)],
        )
        self.assertEqual(
            (unchanged.total_undiscounted, unchanged.total_after), (20, 15)
        )

        removed = self.preview([seniors], [])
        self.assertEqual((removed.paying_more, removed.paying_less), (2, 0))
        self.assertEqual(removed.changes[0].rules_before, ["Seniors"])


class TestCollectionDate(unittest.TestCase):
    def test_suggestion(self):
        self.assertEqual(
            suggested_collection_month(datetime.date(2030, 6, 20)), (2030, 6)
        )
        self.assertEqual(
            suggested_collection_month(datetime.date(2030, 12, 21)), (2031, 1)
        )

    def test_date(self):
        today = datetime.date(2030, 6, 10)

        # Not too soon, and not on a weekend
        self.assertEqual(
            collection_date_for(2030, 6, today), datetime.date(2030, 6, 12)
        )
        self.assertEqual(collection_date_for(2030, 9, today), datetime.date(2030, 9, 2))


if __name__ == "__main__":
    unittest.main()

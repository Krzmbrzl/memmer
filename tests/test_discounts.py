#!/usr/bin/env python3

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime
import unittest
from decimal import Decimal

from sqlalchemy.orm import Session as DBSession

from memmer import BasicFeeAdultsKey, BasicFeeYouthsKey, HourlyFeeKey
from memmer.orm import (
    Base,
    FeeOverride,
    FixedCost,
    Gender,
    Member,
    MemberDiscount,
    RankBy,
    Session,
)
from memmer.queries import (
    Rule,
    compute_monthly_fee,
    legacy_discount_rules,
    evaluate_monthly_fee,
    format_fee_summary,
    collect_fee_breakdown,
    load_rules,
    make_relation,
    parse_percentages,
)

from tests.db_backends import DatabaseTestCase

TODAY = datetime.date(2030, 6, 1)


def rule(name: str, percentages: str, **kwargs) -> Rule:
    return Rule(name=name, percentages=parse_percentages(percentages), **kwargs)


class TestPercentages(unittest.TestCase):
    def test_parsing(self):
        self.assertEqual(
            parse_percentages("100, 75%,0"), (Decimal(100), Decimal(75), Decimal(0))
        )
        for invalid in ("", "a", "101", "-1", "50,", "NaN"):
            with self.assertRaises(ValueError, msg=invalid):
                parse_percentages(invalid)


class TestDiscountsSQLite(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        Base.metadata.create_all(self.engine)
        self.db = DBSession(self.engine)
        self.addCleanup(self.db.close)

        self.db.add_all(
            [
                FixedCost(name=BasicFeeAdultsKey, cost=Decimal(5)),
                FixedCost(name=BasicFeeYouthsKey, cost=Decimal(4)),
                FixedCost(name=HourlyFeeKey, cost=Decimal(10)),
            ]
        )
        self.member = self.add_member("Adult", 1990)

    def add_member(self, name: str, birth_year: int, **kwargs) -> Member:
        values = dict(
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
        values.update(kwargs)
        member = Member(**values)
        self.db.add(member)
        self.db.commit()
        return member

    def participate(self, member: Member, name: str, **kwargs) -> None:
        course = Session(name=name, **kwargs)
        self.db.add(course)
        member.participating_sessions.append(course)
        self.db.flush()
        # Participations start today by default, which may be after TODAY
        self.db.commit()

    def fee(self, *rules: Rule, member=None) -> Decimal:
        return compute_monthly_fee(
            self.db, member or self.member, target_date=TODAY, rules=list(rules)
        )

    def test_rules_survive_the_database(self):
        stored = rule("x", "100,12.5", rank_by=RankBy.Hours, trainer=False)
        self.db.add(stored.to_row())
        self.db.commit()

        (loaded,) = load_rules(self.db)

        self.assertIsNotNone(loaded.id)
        self.assertEqual(loaded, Rule(**{**vars(stored), "id": loaded.id}))

    def test_stored_rules_are_used_by_default(self):
        self.assertEqual(
            compute_monthly_fee(self.db, self.member, target_date=TODAY), 5
        )

        self.db.add(rule("half", "50").to_row())
        self.db.commit()

        self.assertEqual(
            compute_monthly_fee(self.db, self.member, target_date=TODAY),
            Decimal("2.5"),
        )

    def test_conditions(self):
        # 40 years old, a member for 10 years
        matching = [
            {"min_age": 40},
            {"max_age": 40},
            {"min_membership_years": 10},
            {"trainer": False},
            {"honorary": False},
        ]
        failing = [
            {"min_age": 41},
            {"max_age": 39},
            {"min_membership_years": 11},
            {"trainer": True},
            {"honorary": True},
            {"assigned_only": True},
        ]

        for conditions in matching:
            self.assertEqual(self.fee(rule("r", "0", **conditions)), 0, conditions)
        for conditions in failing:
            self.assertEqual(self.fee(rule("r", "0", **conditions)), 5, conditions)

    def test_assigned_rule(self):
        stored = rule("student", "50", assigned_only=True).to_row()
        other = self.add_member("Other", 1990)
        self.db.add(stored)
        self.db.flush()
        self.db.add(MemberDiscount(member_id=self.member.id, rule_id=stored.id))
        self.db.commit()

        rules = load_rules(self.db)

        self.assertEqual(self.fee(*rules), Decimal("2.5"))
        self.assertEqual(self.fee(*rules, member=other), 5)

    def test_cheapest_rule_per_group_and_groups_multiply(self):
        half = rule("half", "50")
        most = rule("most", "80")

        self.assertEqual(self.fee(half, most), Decimal("2.5"))
        self.assertEqual(
            self.fee(half, rule("most", "80", group_name="other")), Decimal("2")
        )

    def test_applies_to(self):
        self.participate(self.member, "fixed", membership_fee=Decimal(16))
        self.participate(self.member, "hourly", duration=Decimal(1))

        for parts, expected in (
            ({"base_fee": True}, 26),
            ({"fixed_sessions": True}, 15),
            ({"hourly_sessions": True}, 21),
        ):
            only = dict(base_fee=False, fixed_sessions=False, hourly_sessions=False)
            only.update(parts)
            self.assertEqual(self.fee(rule("r", "0", **only)), expected, parts)

    def test_session_ranking_of_fixed_sessions_only(self):
        self.participate(self.member, "hourly", duration=Decimal(3))
        self.participate(self.member, "a", membership_fee=Decimal(16))
        self.participate(self.member, "b", membership_fee=Decimal(12))

        ranked = rule(
            "r",
            "100,50",
            rank_by=RankBy.Sessions,
            base_fee=False,
            hourly_sessions=False,
        )

        self.assertEqual(self.fee(ranked), 5 + 30 + 16 + 6)

    def test_hours_are_counted_across_sessions(self):
        self.participate(self.member, "short", duration=Decimal("1.5"))
        self.participate(self.member, "long", duration=Decimal("1.75"))
        self.participate(self.member, "fixed", membership_fee=Decimal(16))

        ranked = rule("r", "100,100,50,0", rank_by=RankBy.Hours, base_fee=False)

        # Hours 1.75 to 3.25 of the short session: 0.25h full, 1h half, 0.25h free
        self.assertEqual(self.fee(ranked), 5 + 16 + Decimal("17.5") + Decimal("7.5"))

    def test_unending_fractions_stay_exact(self):
        self.participate(self.member, "a", duration=Decimal("1.5"))
        self.participate(self.member, "b", duration=Decimal("1.5"))

        ranked = rule("r", "100,100,50", rank_by=RankBy.Hours, base_fee=False)

        # The second session pays 2/3 of 15
        self.assertEqual(self.fee(ranked), 5 + 15 + 10)

    def test_family_of_three_adults(self):
        others = [self.add_member(name, 1990) for name in ("B", "C")]
        for other in others:
            make_relation(self.db, self.member, other)
        self.db.commit()

        ranked = rule("r", "100,50", rank_by=RankBy.Family, ranked_adults=2)

        fees = [self.fee(ranked, member=m) for m in [self.member] + others]
        self.assertEqual(sorted(fees), [Decimal("2.5"), 5, 5])
        self.assertEqual(
            self.fee(rule("r", "0", rank_by=RankBy.Family, max_adults=2)), 5
        )

    def test_adult_takes_the_rank_above_a_child_with_the_same_fee(self):
        self.db.add_all(legacy_discount_rules())
        second = self.add_member("Second", 1990)
        family = [self.member, second]
        family += [self.add_member(name, 2020) for name in ("X", "Y", "Z")]
        for other in family[1:]:
            make_relation(self.db, self.member, other)
        # One adult pays as little as the children
        self.db.add(FeeOverride(member_id=second.id, amount=Decimal(4)))
        self.db.commit()

        total = sum(compute_monthly_fee(self.db, m, target_date=TODAY) for m in family)

        # 5 and 4 in full, two children at half, one child free
        self.assertEqual(total, 5 + 4 + 2 + 2)

    def test_preview_ranks_a_member_with_its_assigned_discounts(self):
        child = self.add_member("Child", 2020)
        sibling = self.add_member("Sibling", 2020)
        self.participate(sibling, "cheaper", membership_fee=Decimal(14))
        make_relation(self.db, child, sibling)
        self.db.commit()

        # The unsaved copy of the child the GUI previews
        preview = Member(
            birthday=child.birthday,
            entry_date=child.entry_date,
            participating_sessions=[Session(membership_fee=Decimal(16), name="c")],
        )
        preview.relatives = [sibling]

        fee = compute_monthly_fee(
            self.db,
            preview,
            target_date=TODAY,
            rules=[
                Rule(
                    "own",
                    parse_percentages("50"),
                    group_name="o",
                    id=1,
                    assigned_only=True,
                ),
                rule("siblings", "100,50", rank_by=RankBy.Family),
            ],
            member_id=child.id,
            assigned_rule_ids={1},
        )

        # With its own discount the child pays less than the sibling
        self.assertEqual(fee, 5)

    def test_evaluation_names_the_rules_that_reduced_the_fee(self):
        result = evaluate_monthly_fee(
            self.db,
            self.member,
            target_date=TODAY,
            rules=[
                rule("half", "50"),
                rule("most", "80"),
                rule("none", "100", group_name="x"),
            ],
        )

        self.assertEqual((result.gross, result.total), (5, Decimal("2.5")))
        self.assertEqual(result.applied_rules, ["half"])

    def summary(self) -> str:
        breakdown = collect_fee_breakdown(self.db, self.member, target_date=TODAY)
        return format_fee_summary(breakdown, str)

    def test_summary_shows_partial_discounts_per_term(self):
        self.participate(self.member, "a", membership_fee=Decimal(16))
        self.db.add_all(
            [
                rule(
                    "base", "50", fixed_sessions=False, hourly_sessions=False
                ).to_row(),
                rule("all", "80", group_name="other").to_row(),
            ]
        )
        self.db.commit()

        self.assertEqual(self.summary(), "80% * (50% * 5€ (Base fee) + 16€ (a))")

    def test_summary_of_competing_discounts(self):
        self.participate(self.member, "a", membership_fee=Decimal(16))
        self.db.add_all(
            [
                rule(
                    "base", "50", fixed_sessions=False, hourly_sessions=False
                ).to_row(),
                rule("all", "80").to_row(),
            ]
        )
        self.db.commit()

        self.assertEqual(self.summary(), "50% * 5€ (Base fee) + 80% * 16€ (a)")


class TestDiscountsPostgreSQL(TestDiscountsSQLite):
    backend = "postgresql"


class TestDiscountsMySQL(TestDiscountsSQLite):
    backend = "mysql"


if __name__ == "__main__":
    unittest.main()

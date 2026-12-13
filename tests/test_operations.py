#!/usr/bin/env python3

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import unittest
import json
import os
import datetime
from decimal import Decimal

import sqlalchemy
import sqlalchemy.orm
import sqlalchemy.exc
from sqlalchemy import select

from memmer.orm import (
    Base,
    Member,
    Session,
    Relation,
    FixedCost,
    OneTimeFee,
    Participation,
    FeeOverride,
    DiscountRule,
    MemberDiscount,
)
from memmer.queries import (
    are_related,
    make_relation,
    drop_relation,
    get_relatives,
    get_fixed_cost,
    compute_monthly_fee,
    compute_total_fee,
    legacy_discount_rules,
    collect_fee_breakdown,
)
from memmer import (
    AdmissionFeeKey,
    BasicFeeAdultsKey,
    BasicFeeYouthsKey,
    BasicFeeTrainersKey,
    ProcessingFeeKey,
)


working_dir = os.path.dirname(os.path.realpath(__file__))
test_data_dir = os.path.join(working_dir, "test_data")


def get_users(session):
    sally = session.scalars(
        select(Member).where(
            (Member.first_name == "Sally") & (Member.last_name == "Smoldriski")
        )
    ).one()
    sam = session.scalars(
        select(Member).where(
            (Member.first_name == "Sam") & (Member.last_name == "Smoldriski")
        )
    ).one()
    yoshi = session.scalars(
        select(Member).where(
            (Member.first_name == "Yoshi") & (Member.last_name == "Young")
        )
    ).one()
    dirk = session.scalars(
        select(Member).where(
            (Member.first_name == "Dirk") & (Member.last_name == "Nowitzki")
        )
    ).one()
    marilyn = session.scalars(
        select(Member).where(
            (Member.first_name == "Marilyn") & (Member.last_name == "Monroe")
        )
    ).one()

    return (sally, sam, yoshi, dirk, marilyn)


def get_sessions(session):
    shortSession = session.scalars(
        select(Session).where(Session.name == "Short session")
    ).first()
    mediumSession = session.scalars(
        select(Session).where(Session.name == "Medium session")
    ).first()
    longSession = session.scalars(
        select(Session).where(Session.name == "Long session")
    ).first()

    assert shortSession != None
    assert mediumSession != None
    assert longSession != None

    return (shortSession, mediumSession, longSession)


# Taken from https://stackoverflow.com/a/16310732/3907364
def date_hook(json_dict):
    for key, value in json_dict.items():
        try:
            json_dict[key] = datetime.datetime.strptime(value, "%Y-%m-%d").date()
        except:
            pass
    return json_dict


class TestOperations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = sqlalchemy.create_engine("sqlite:///:memory:")
        Base.metadata.create_all(cls.engine)
        cls.Session = sqlalchemy.orm.sessionmaker(bind=cls.engine)

        with open(os.path.join(test_data_dir, "members.json"), "r") as memberFile:
            membersJSON = json.load(memberFile, object_hook=date_hook)
        with open(os.path.join(test_data_dir, "sessions.json"), "r") as sessionFile:
            sessionsJSON = json.load(sessionFile, object_hook=date_hook)

        with cls.Session() as session:
            for currentMember in membersJSON["members"]:
                memberObj = Member(**currentMember)

                session.add(memberObj)
                session.commit()
            for currentSession in sessionsJSON["sessions"]:
                sessionObj = Session(**currentSession)

                session.add(sessionObj)

            # Establish relationships
            sally = session.scalars(
                select(Member).where(
                    (Member.first_name == "Sally") & (Member.last_name == "Smoldriski")
                )
            ).first()
            sam = session.scalars(
                select(Member).where(
                    (Member.first_name == "Sam") & (Member.last_name == "Smoldriski")
                )
            ).first()
            assert sally != None
            assert sam != None
            session.add(Relation(first_id=sally.id, second_id=sam.id))

            # set fixed costs
            fixed_costs = [
                FixedCost(name=AdmissionFeeKey, cost=15),
                FixedCost(name=BasicFeeAdultsKey, cost=5),
                FixedCost(name=BasicFeeYouthsKey, cost=4),
                FixedCost(name=ProcessingFeeKey, cost=15),
                FixedCost(name=BasicFeeTrainersKey, cost=1),
            ]
            session.add_all(fixed_costs)
            session.add_all(legacy_discount_rules())

            session.commit()

    def test_relationships(self):
        with self.Session() as session:
            sally, sam, _, dirk, _ = get_users(session)

            # Check current relations
            self.assertTrue(are_related(session, sam, sally))
            self.assertTrue(are_related(session, sally, sam))
            self.assertFalse(are_related(session, sally, dirk))
            self.assertFalse(are_related(session, dirk, sally))

            # Add dirk into the relation
            # (note that by means of transitivity, that means dirk is also related to sally)
            make_relation(session, sally, dirk)

            self.assertTrue(are_related(session, sam, sally))
            self.assertTrue(are_related(session, sally, dirk))
            self.assertTrue(are_related(session, dirk, sam))

            # Remove dirk again
            drop_relation(session, sally, dirk)
            drop_relation(session, dirk, sam)

            self.assertTrue(are_related(session, sam, sally))
            self.assertFalse(are_related(session, sally, dirk))
            self.assertFalse(are_related(session, dirk, sam))

            # Get relatives
            self.assertListEqual(get_relatives(session, sally), [sam])
            self.assertListEqual(get_relatives(session, sam), [sally])
            self.assertListEqual(get_relatives(session, dirk), [])

    def test_monthly_fee_calculation(self):
        with self.Session() as session:
            sally, sam, yoshi, dirk, marilyn = get_users(session)
            shortSession, mediumSession, longSession = get_sessions(session)

            youth_base_fee = get_fixed_cost(session, BasicFeeYouthsKey)
            adult_base_fee = get_fixed_cost(session, BasicFeeAdultsKey)
            trainer_base_fee = get_fixed_cost(session, BasicFeeTrainersKey)

            # Youth basic fee
            self.assertEqual(
                compute_monthly_fee(session, sally),
                youth_base_fee,
            )
            # Adult basic fee
            self.assertEqual(
                compute_monthly_fee(session, dirk),
                adult_base_fee,
            )
            # Youth basic fee with sibling discount
            self.assertEqual(
                compute_monthly_fee(session, sam),
                youth_base_fee / 2,
            )
            # Trainer basic fee
            dirk.trained_sessions = [shortSession]
            self.assertEqual(
                compute_monthly_fee(session, dirk),
                trainer_base_fee,
            )
            dirk.trained_sessions = []

            # The most expensive sibling has to pay fully
            sam.participating_sessions.append(mediumSession)
            sally.participating_sessions.append(shortSession)
            self.assertEqual(
                compute_monthly_fee(session, sam),
                youth_base_fee + 20,
            )
            self.assertEqual(
                compute_monthly_fee(session, sally),
                (youth_base_fee + 16) / 2,
            )

            # First session costs 100%, second 75% and all other are free
            dirk.participating_sessions.append(longSession)
            dirk.participating_sessions.append(shortSession)
            dirk.participating_sessions.append(mediumSession)
            self.assertEqual(
                compute_monthly_fee(session, dirk),
                adult_base_fee + 28 + Decimal(20 * 0.75),
            )

            # Family bonus
            sally.participating_sessions = [shortSession]
            sam.participating_sessions = [shortSession]
            yoshi.participating_sessions = [shortSession]
            dirk.participating_sessions = [shortSession]
            marilyn.participating_sessions = [shortSession]

            make_relation(session, sally, yoshi)
            make_relation(session, sam, sally)
            make_relation(session, sam, dirk)
            make_relation(session, sally, marilyn)

            family_total = compute_monthly_fee(session, sally)
            family_total += compute_monthly_fee(session, sam)
            family_total += compute_monthly_fee(session, yoshi)
            family_total += compute_monthly_fee(session, dirk)
            family_total += compute_monthly_fee(session, marilyn)

            # In a family, most expensive pair pays full, the following members (children)
            # pay 50% and beyond that further children go free
            self.assertEqual(
                family_total,
                2 * (adult_base_fee + 16) + 2 * Decimal("0.5") * (youth_base_fee + 16),
            )

    def make_transient(self, session, member):
        """A transient stand-in for a persisted member, mimicking the unsaved
        copy the GUI previews: same relevant inputs, but no id of its own."""
        dummy = Member()
        dummy.birthday = member.birthday
        dummy.entry_date = member.entry_date
        dummy.participating_sessions = list(member.participating_sessions)
        dummy.trained_sessions = list(member.trained_sessions)
        dummy.relatives = get_relatives(session, member)
        self.assertIsNone(dummy.id)
        return dummy

    def test_discount_with_transient_member(self):
        # The GUI previews a member's fee via a transient (unsaved) Member whose
        # own id is None, passing the real id separately for the tie-break. Sally
        # and Sam are siblings with equal (base youth) fees, so they tie for the
        # most expensive; exactly one has to pay fully.
        with self.Session() as session:
            sally, sam, _, _, _ = get_users(session)

            def preview(member, **kwargs):
                return compute_monthly_fee(
                    session, self.make_transient(session, member), **kwargs
                )

            youth_base_fee = get_fixed_cost(session, BasicFeeYouthsKey)
            sally_fee = preview(sally, member_id=sally.id)
            sam_fee = preview(sam, member_id=sam.id)

            # The preview must match the persisted computation: exactly one pays
            # fully and both views agree on which one.
            self.assertEqual({sally_fee, sam_fee}, {youth_base_fee, youth_base_fee / 2})
            paid_full = sally if sally_fee == youth_base_fee else sam
            self.assertEqual(compute_monthly_fee(session, paid_full), youth_base_fee)

            # A brand-new member (no id yet) yields to the persisted sibling.
            new_member = self.make_transient(session, sally)
            new_member.relatives = [sally]
            self.assertEqual(
                compute_monthly_fee(session, new_member), youth_base_fee / 2
            )

    def test_total_fee_calculation(self):
        with self.Session() as session:
            sally, sam, yoshi, dirk, marilyn = get_users(session)
            shortSession, mediumSession, longSession = get_sessions(session)

            youth_base_fee = get_fixed_cost(session, BasicFeeYouthsKey)
            adult_base_fee = get_fixed_cost(session, BasicFeeAdultsKey)

            # Total fee = monthly fee + one-time fees
            dirk.one_time_fees = [
                OneTimeFee(reason="Sample one-time fee", amount=20),
                OneTimeFee(reason="Another", amount=10),
            ]
            self.assertEqual(compute_total_fee(session, dirk), adult_base_fee + 20 + 10)

            # One-time fee are not affected by discounts and also don't influence who pays
            # fully
            sam.participating_sessions.append(shortSession)
            sam.one_time_fees.append(OneTimeFee(reason="Test", amount=10))
            sally.participating_sessions.append(mediumSession)
            self.assertEqual(
                compute_total_fee(session, sam), (youth_base_fee + 16) / 2 + 10
            )
            self.assertEqual(compute_total_fee(session, sally), youth_base_fee + 20)

    def test_fee_breakdown(self):
        # Dirk has no relatives, so no sibling/family discount interferes and the
        # breakdown is deterministic.
        with self.Session() as session:
            _, _, _, dirk, _ = get_users(session)
            shortSession, mediumSession, longSession = get_sessions(session)

            adult_base_fee = get_fixed_cost(session, BasicFeeAdultsKey)

            # Base fee only: a base component plus a (neutral) discount marker.
            breakdown = collect_fee_breakdown(session, dirk)
            self.assertEqual([c.kind for c in breakdown.components], ["base", "discount"])
            base = breakdown.components[0]
            self.assertEqual(base.label, BasicFeeAdultsKey)
            self.assertEqual(base.amount, adult_base_fee)
            self.assertEqual(breakdown.components[1].ratio, Decimal(1))
            self.assertEqual(breakdown.total, compute_total_fee(session, dirk))

            # Most expensive session 100%, second 75%, third free; plus a one-time fee.
            dirk.participating_sessions.append(longSession)
            dirk.participating_sessions.append(mediumSession)
            dirk.participating_sessions.append(shortSession)
            dirk.one_time_fees = [OneTimeFee(reason="Admission", amount=15)]

            breakdown = collect_fee_breakdown(session, dirk)
            self.assertEqual(
                [c.kind for c in breakdown.components],
                ["base", "session", "session", "discount", "onetime"],
            )
            full, partial = [c for c in breakdown.components if c.kind == "session"]
            self.assertEqual(full.label, longSession.name)
            self.assertEqual(full.ratio, Decimal(1))
            self.assertEqual(full.amount, longSession.membership_fee)
            self.assertEqual(partial.label, mediumSession.name)
            self.assertEqual(partial.ratio, Decimal("0.75"))
            assert mediumSession.membership_fee is not None
            self.assertEqual(
                partial.amount, Decimal("0.75") * mediumSession.membership_fee
            )
            onetime = next(c for c in breakdown.components if c.kind == "onetime")
            self.assertEqual(onetime.label, "Admission")
            self.assertEqual(onetime.amount, Decimal(15))

            # The breakdown's total is the authoritative figure and never
            # double-counts the discounted monthly components.
            self.assertEqual(breakdown.total, compute_total_fee(session, dirk))

            # An override short-circuits to a single override component (one-time
            # fees still apply on top).
            session.add(FeeOverride(member_id=dirk.id, amount=Decimal(99)))
            session.flush()
            breakdown = collect_fee_breakdown(session, dirk)
            self.assertEqual(
                [c.kind for c in breakdown.components], ["override", "onetime"]
            )
            self.assertEqual(breakdown.components[0].amount, Decimal(99))
            self.assertEqual(breakdown.total, Decimal(99) + 15)

    def test_participation_dates(self):
        with self.Session() as session:
            sally, sam, _, dirk, _ = get_users(session)
            shortSession, mediumSession, longSession = get_sessions(session)

            youth_base_fee = get_fixed_cost(session, BasicFeeYouthsKey)
            adult_base_fee = get_fixed_cost(session, BasicFeeAdultsKey)

            today = datetime.datetime.now().date()
            tomorrow = today + datetime.timedelta(days=1)
            yesterday = today - datetime.timedelta(days=1)

            part1 = Participation(
                member_id=dirk.id, session_id=shortSession.id, since=tomorrow
            )
            part2 = Participation(
                member_id=dirk.id,
                session_id=longSession.id,
                since=yesterday - datetime.timedelta(days=1),
                until=yesterday,
            )
            session.add_all([part1, part2])

            self.assertTrue(shortSession in dirk.participating_sessions)
            self.assertTrue(longSession in dirk.participating_sessions)
            self.assertEqual(
                compute_monthly_fee(session, dirk, target_date=today), adult_base_fee
            )

            # Ensure future and/or past participations don't influence sibling discount
            part3 = Participation(
                member_id=sam.id, session_id=mediumSession.id, since=tomorrow
            )
            part4 = Participation(
                member_id=sam.id,
                session_id=shortSession.id,
                since=yesterday - datetime.timedelta(days=1),
                until=yesterday,
            )
            session.add_all([part3, part4])

            self.assertEqual(
                compute_monthly_fee(session, sally, target_date=today), youth_base_fee
            )
            self.assertEqual(
                compute_monthly_fee(session, sam, target_date=today), youth_base_fee / 2
            )

    def test_fee_overwrite(self):
        with self.Session() as session:
            sally, sam, _, dirk, _ = get_users(session)
            shortSession, mediumSession, longSession = get_sessions(session)

            youth_base_fee = get_fixed_cost(session, BasicFeeYouthsKey)

            # Setting a fee override will completely bypass the regular monthly fee calculation
            dirk.participating_sessions = [shortSession, longSession]
            session.add(FeeOverride(member_id=dirk.id, amount=Decimal("7.25")))
            self.assertEqual(compute_monthly_fee(session, dirk), Decimal("7.25"))

            # Fee override doesn't override one-time fees though
            session.add(OneTimeFee(member_id=dirk.id, reason="Test", amount=50))
            self.assertEqual(compute_total_fee(session, dirk), Decimal("57.25"))

            # It does influence the sibling discount (if only not all fees are overridden)
            sally.participating_sessions.append(mediumSession)
            sam.participating_sessions.append(shortSession)
            session.add(FeeOverride(member_id=sally.id, amount=0))

            self.assertEqual(compute_monthly_fee(session, sally), 0)
            self.assertEqual(compute_monthly_fee(session, sam), youth_base_fee + 16)

    def test_ex_member(self):
        with self.Session() as session:
            sally, sam, _, _, _ = get_users(session)
            shortSession, _, longSession = get_sessions(session)

            sally.participating_sessions.append(longSession)
            sam.participating_sessions.append(shortSession)

            youth_base_fee = get_fixed_cost(session, BasicFeeYouthsKey)

            before = datetime.datetime.now().date()
            exitDate = before + datetime.timedelta(days=1)
            sally.exit_date = exitDate
            after = exitDate + datetime.timedelta(days=1)

            # Before the exit, sibling discount works as expected
            self.assertEqual(
                compute_monthly_fee(session=session, member=sally, target_date=before),
                youth_base_fee + 28,
            )
            self.assertEqual(
                compute_monthly_fee(session=session, member=sam, target_date=before),
                (youth_base_fee + 16) / 2,
            )

            # From the exit date on all regular fees must be gone
            self.assertEqual(
                compute_monthly_fee(session, sally, target_date=exitDate), 0
            )
            self.assertEqual(compute_total_fee(session, sally, target_date=exitDate), 0)
            self.assertEqual(compute_monthly_fee(session, sally, target_date=after), 0)
            self.assertEqual(compute_total_fee(session, sally, target_date=after), 0)

            # But one-time fees should still be collected
            sally.one_time_fees.append(OneTimeFee(reason="Dummy", amount=5))
            self.assertEqual(
                compute_monthly_fee(session, sally, target_date=exitDate), 0
            )
            self.assertEqual(compute_total_fee(session, sally, target_date=exitDate), 5)
            self.assertEqual(compute_monthly_fee(session, sally, target_date=after), 0)
            self.assertEqual(compute_total_fee(session, sally, target_date=after), 5)

            # Once the sibling has exited, the sibling discount is gone as well
            self.assertEqual(
                compute_monthly_fee(session, sam, target_date=exitDate),
                youth_base_fee + 16,
            )
            self.assertEqual(
                compute_monthly_fee(session, sam, target_date=after),
                youth_base_fee + 16,
            )

    def test_honorary_member(self):
        with self.Session() as session:
            _, _, _, dirk, _ = get_users(session)
            shortSession, _, _ = get_sessions(session)

            # Honorary members don't have to pay the base fee
            honorary = session.scalars(
                select(DiscountRule).where(DiscountRule.name == "Honorary members")
            ).one()
            session.add(MemberDiscount(member_id=dirk.id, rule_id=honorary.id))
            self.assertEqual(compute_monthly_fee(session, dirk), 0)

            dirk.participating_sessions.append(shortSession)
            self.assertEqual(compute_monthly_fee(session, dirk), 16)


if __name__ == "__main__":
    unittest.main()

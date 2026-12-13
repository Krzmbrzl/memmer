# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from typing import AbstractSet, Callable, List, Optional, Sequence

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from datetime import date, datetime
from fractions import Fraction

from sqlalchemy.orm import Session
from sqlalchemy import select

import memmer.orm as morm
from memmer import (
    BasicFeeAdultsKey,
    BasicFeeYouthsKey,
    BasicFeeTrainersKey,
    HourlyFeeKey,
)
from memmer.queries import get_relatives
from memmer.utils import nominal_year_diff, is_active

from .fixed_costs import get_fixed_cost
from .discounts import (
    CHILD_AGE_LIMIT,
    FamilyMember,
    FeePart,
    PartKind,
    Person,
    Rule,
    evaluate_rules,
    family_rank,
    get_assigned_rule_ids,
    load_rules,
)


@dataclass
class FeeComponent:
    """One contribution to a member's fee, recorded as the fee is computed.

    ``kind`` is one of ``base``, ``session``, ``onetime``, ``discount`` or
    ``override``. ``base_amount`` is the undiscounted figure, ``ratio`` the
    factor applied to it (e.g. ``0.75`` for the second session) and ``amount``
    the resulting contribution. Reductions that concern the whole monthly fee
    are reported by a ``discount`` component instead, whose
    ``base_amount``/``amount`` are the monthly sum before/after it."""

    kind: str
    label: str
    base_amount: Decimal
    ratio: Decimal
    amount: Decimal


@dataclass
class FeeBreakdown:
    """The itemized components behind a member's total fee.

    ``total`` is taken straight from :func:`compute_total_fee`, so the breakdown
    never re-implements the fee arithmetic and cannot drift from it."""

    components: List[FeeComponent] = field(default_factory=list)
    total: Decimal = Decimal(0)


@dataclass
class MonthlyFee:
    """A member's monthly fee and how it came about"""

    total: Decimal = Decimal(0)
    # The fee without any discounts
    gross: Decimal = Decimal(0)
    components: List[FeeComponent] = field(default_factory=list)
    # Names of the discount rules that reduced the fee
    applied_rules: List[str] = field(default_factory=list)


def delete_all(collection, indices):
    for i in sorted(indices, reverse=True):
        del collection[i]

    return collection


def compute_hourly_fee(duration: Decimal, hourly_fee: Decimal) -> Decimal:
    """Monthly fee of a weekly lesson of ``duration`` hours, given the monthly fee
    per weekly hour"""
    return (duration * hourly_fee).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def get_session_fee(session: Session, course: morm.Session) -> Decimal:
    """The undiscounted monthly fee of participating in the given session"""
    if course.membership_fee is not None:
        return course.membership_fee

    assert course.duration is not None
    hourly_fee = get_fixed_cost(session=session, key=HourlyFeeKey)

    return compute_hourly_fee(course.duration, hourly_fee)


def _get_override(session: Session, member_id: Optional[int]):
    return session.scalar(
        select(morm.FeeOverride).where(morm.FeeOverride.member_id == member_id)
    )


def _fee_parts(
    session: Session, member: morm.Member, target_date: date
) -> List[FeePart]:
    """The undiscounted parts of the member's monthly fee: the base fee followed
    by the sessions, most expensive first"""
    if len(member.trained_sessions) > 0:
        base_key = BasicFeeTrainersKey
    elif nominal_year_diff(member.birthday, target_date) < CHILD_AGE_LIMIT:
        base_key = BasicFeeYouthsKey
    else:
        base_key = BasicFeeAdultsKey

    base = FeePart(
        kind=PartKind.Base,
        name=base_key,
        fee=get_fixed_cost(session=session, key=base_key),
    )

    # Fetch all of the member's participations up front, keyed by session, so
    # the loop below doesn't issue one SELECT per participating session.
    participations = {
        p.session_id: p
        for p in session.scalars(
            select(morm.Participation).where(
                morm.Participation.member_id == member.id
            )
        ).all()
    }

    sessions: List[FeePart] = []
    for course in member.participating_sessions:
        participation = participations.get(course.id)

        if participation is None or (
            participation.since <= target_date
            and (participation.until is None or participation.until > target_date)
        ):
            hourly = course.membership_fee is None
            sessions.append(
                FeePart(
                    kind=PartKind.HourlySession if hourly else PartKind.FixedSession,
                    name=course.name,
                    fee=get_session_fee(session, course),
                    hours=course.duration if hourly else None,
                )
            )

    # Sort by fee (with the name as a deterministic tie-break) so the result is
    # identical regardless of insertion order.
    sessions.sort(key=lambda e: (e.fee, e.name), reverse=True)

    return [base] + sessions


def _person(
    member: morm.Member, target_date: date, assigned: AbstractSet[int]
) -> Person:
    return Person(
        age=nominal_year_diff(member.birthday, target_date),
        membership_years=nominal_year_diff(member.entry_date, target_date),
        is_trainer=len(member.trained_sessions) > 0,
        is_honorary=bool(member.is_honorary_member),
        assigned=frozenset(assigned),
    )


def _to_decimal(value: Fraction) -> Decimal:
    return Decimal(value.numerator) / Decimal(value.denominator)


def _family_fee(
    session: Session,
    member: morm.Member,
    target_date: date,
    rules: Sequence[Rule],
    assigned_rule_ids: AbstractSet[int],
) -> Fraction:
    """The fee by which a relative is ranked in family discounts"""
    override = _get_override(session, member.id)
    if override is not None:
        return Fraction(override.amount)

    parts = _fee_parts(session, member, target_date)
    person = _person(member, target_date, assigned_rule_ids)
    discounts = evaluate_rules(rules, person, parts, lambda _: None)

    return sum(
        (Fraction(p.fee) * d.share for p, d in zip(parts, discounts)), Fraction(0)
    )


def evaluate_monthly_fee(
    session: Session,
    member: morm.Member,
    apply_discounts: bool = True,
    target_date: date = datetime.now().date(),
    rules: Optional[Sequence[Rule]] = None,
    member_id: Optional[int] = None,
    assigned_rule_ids: Optional[AbstractSet[int]] = None,
) -> MonthlyFee:
    """Computes the given member's monthly fee, rounded to cents.

    ``rules`` are the discount rules to apply, by default the stored ones.

    ``member`` may be a transient stand-in for a persisted member (e.g. the
    unsaved member the GUI previews), whose own ``id`` isn't populated. Pass
    ``member_id`` so that family discounts rank it as its persisted self, and
    ``assigned_rule_ids`` for the rules assigned to it."""

    if member.exit_date is not None and member.exit_date <= target_date:
        return MonthlyFee()
    if member.entry_date > target_date:
        return MonthlyFee()

    # A fee override for this member makes any of the below superfluous
    override = _get_override(session, member.id)
    if override is not None:
        component = FeeComponent(
            kind="override",
            label="",
            base_amount=override.amount,
            ratio=Decimal(1),
            amount=override.amount,
        )
        return MonthlyFee(
            total=override.amount, gross=override.amount, components=[component]
        )

    parts = _fee_parts(session, member, target_date)
    gross = sum((part.fee for part in parts), Decimal(0))
    result = MonthlyFee(gross=gross)

    if not apply_discounts:
        rules = []
    elif rules is None:
        rules = load_rules(session)

    if member_id is None:
        member_id = member.id
    if assigned_rule_ids is None:
        assigned_rule_ids = get_assigned_rule_ids(session, member.id)

    family: List[FamilyMember] = []

    def rank_in_family(rule: Rule) -> Optional[int]:
        # Only gathered if there is a family discount at all
        if not family:
            others = [r for r in rules if r.rank_by != morm.RankBy.Family]
            relatives = get_relatives(session=session, member=member)
            for current in relatives + [member]:
                if current is not member and not is_active(current, target_date):
                    continue
                age = nominal_year_diff(current.birthday, target_date)
                family.append(
                    FamilyMember(
                        member_id=member_id if current is member else current.id,
                        is_child=age < CHILD_AGE_LIMIT,
                        fee=_family_fee(
                            session,
                            current,
                            target_date,
                            others,
                            # The member itself may be a stand-in without an id
                            (
                                assigned_rule_ids
                                if current is member
                                else get_assigned_rule_ids(session, current.id)
                            ),
                        ),
                    )
                )

        return family_rank(rule, family)

    person = _person(member, target_date, assigned_rule_ids)
    discounts = evaluate_rules(rules, person, parts, rank_in_family)

    # Show reductions of the whole fee separately, unless they can't be told
    # apart from the other ones
    competing = any(d.competing for d in discounts)
    whole_share = Fraction(1) if competing else discounts[0].whole_share

    total = Fraction(0)
    listed = Fraction(0)
    for part, discount in zip(parts, discounts):
        share = discount.share if competing else discount.part_share
        total += Fraction(part.fee) * discount.share
        listed += Fraction(part.fee) * share

        for name in discount.applied:
            if part.fee > 0 and name not in result.applied_rules:
                result.applied_rules.append(name)

        if share > 0:
            is_base = part.kind == PartKind.Base
            result.components.append(
                FeeComponent(
                    kind="base" if is_base else "session",
                    label=part.name,
                    base_amount=part.fee,
                    ratio=_to_decimal(share),
                    amount=_to_decimal(Fraction(part.fee) * share),
                )
            )

    result.total = _to_decimal(total).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    if apply_discounts:
        result.components.append(
            FeeComponent(
                kind="discount",
                label="",
                base_amount=_to_decimal(listed),
                ratio=_to_decimal(whole_share),
                amount=_to_decimal(total),
            )
        )

    return result


def compute_monthly_fee(
    session: Session,
    member: morm.Member,
    apply_discounts: bool = True,
    target_date: date = datetime.now().date(),
    record: Optional[Callable[[FeeComponent], None]] = None,
    rules: Optional[Sequence[Rule]] = None,
    member_id: Optional[int] = None,
    assigned_rule_ids: Optional[AbstractSet[int]] = None,
) -> Decimal:
    """Computes the given member's monthly fee (see
    :func:`evaluate_monthly_fee`).

    When ``record`` is given, it is invoked with a :class:`FeeComponent` for
    each contribution, so a caller can obtain an itemized breakdown without
    re-implementing any of the fee logic."""

    result = evaluate_monthly_fee(
        session=session,
        member=member,
        apply_discounts=apply_discounts,
        target_date=target_date,
        rules=rules,
        member_id=member_id,
        assigned_rule_ids=assigned_rule_ids,
    )

    if record is not None:
        for component in result.components:
            record(component)

    return result.total


def compute_total_fee(
    session: Session,
    member: morm.Member,
    target_date: date = datetime.now().date(),
    record: Optional[Callable[[FeeComponent], None]] = None,
) -> Decimal:
    """Computes the current fee of the given member. The total fee consists of the
    monthly fee plus all outstanding one-time fees.

    ``record`` behaves as in :func:`compute_monthly_fee`; one-time fees are
    emitted as ``onetime`` components in addition to the monthly ones."""

    fee = compute_monthly_fee(
        session=session, member=member, target_date=target_date, record=record
    )

    for current_fee in member.one_time_fees:
        fee += current_fee.amount
        if record is not None:
            record(
                FeeComponent(
                    kind="onetime",
                    label=current_fee.reason,
                    base_amount=current_fee.amount,
                    ratio=Decimal(1),
                    amount=current_fee.amount,
                )
            )

    return fee


def collect_fee_breakdown(
    session: Session,
    member: morm.Member,
    target_date: date = datetime.now().date(),
) -> FeeBreakdown:
    """Returns the itemized breakdown behind the member's total fee.

    This is a thin wrapper around :func:`compute_total_fee`: it records the
    components it already computes and keeps that function's return value as the
    authoritative total. It contains no fee logic of its own."""

    breakdown = FeeBreakdown()
    breakdown.total = compute_total_fee(
        session=session,
        member=member,
        target_date=target_date,
        record=breakdown.components.append,
    )
    return breakdown

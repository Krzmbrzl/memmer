# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""Evaluation of the club's discount rules.

A rule names the parts of the fee it reduces, the conditions a member has to
meet, what to rank by and the percentages to pay by rank (the last one repeats):

- Nothing: the first percentage applies.
- Sessions: the member's sessions among the reduced parts, most expensive first.
- Hours: the member's weekly hours in sessions charged by the hour. Sessions are
  laid end to end, longest first; one spanning several hours with different
  percentages pays their average, weighted by time.
- Family: the active members of the family, the one with the highest fee first.

Each part of the fee gets, per group, the cheapest percentage of the group's
matching rules. The results of the groups are multiplied.

Factors are fractions, so that pro-rata shares of hours stay exact."""

from typing import Callable, FrozenSet, List, Optional, Sequence, Tuple, Dict

import enum
import math
from dataclasses import dataclass, field, fields, replace
from decimal import Decimal, InvalidOperation
from fractions import Fraction

from sqlalchemy import select
from sqlalchemy.orm import Session

from memmer.orm import DiscountRule, MemberDiscount, RankBy

DEFAULT_GROUP = "General"
CHILD_AGE_LIMIT = 18


class PartKind(enum.Enum):
    Base = 0
    FixedSession = 1
    HourlySession = 2


@dataclass(frozen=True)
class FeePart:
    """One undiscounted part of a member's monthly fee"""

    kind: PartKind
    name: str
    fee: Decimal
    # Weekly duration of a session charged by the hour
    hours: Optional[Decimal] = None


@dataclass(frozen=True)
class Person:
    """What rules can ask about the member receiving a discount"""

    age: int
    membership_years: int
    is_trainer: bool
    is_honorary: bool
    assigned: FrozenSet[int] = frozenset()


@dataclass(frozen=True)
class FamilyMember:
    member_id: Optional[int]
    is_child: bool
    # The fee including all discounts but the family ones
    fee: Fraction


@dataclass(frozen=True)
class Rule:
    """A discount rule, detached from the database (see DiscountRule)"""

    name: str
    percentages: Tuple[Decimal, ...]
    group_name: str = DEFAULT_GROUP
    rank_by: RankBy = RankBy.Nothing
    base_fee: bool = True
    fixed_sessions: bool = True
    hourly_sessions: bool = True
    assigned_only: bool = False
    min_age: Optional[int] = None
    max_age: Optional[int] = None
    min_membership_years: Optional[int] = None
    trainer: Optional[bool] = None
    honorary: Optional[bool] = None
    min_children: Optional[int] = None
    min_adults: Optional[int] = None
    max_adults: Optional[int] = None
    ranked_adults: Optional[int] = None
    id: Optional[int] = None

    def applies_to(self, kind: PartKind) -> bool:
        if kind == PartKind.Base:
            return self.base_fee and self.rank_by not in (RankBy.Sessions, RankBy.Hours)
        if kind == PartKind.FixedSession:
            return self.fixed_sessions and self.rank_by != RankBy.Hours
        return self.hourly_sessions

    @property
    def covers_whole_fee(self) -> bool:
        """Whether the rule reduces every part of the fee by the same percentage"""
        return all(self.applies_to(kind) for kind in PartKind)

    def accepts(self, person: Person) -> bool:
        if self.assigned_only and self.id not in person.assigned:
            return False
        if self.min_age is not None and person.age < self.min_age:
            return False
        if self.max_age is not None and person.age > self.max_age:
            return False
        if (
            self.min_membership_years is not None
            and person.membership_years < self.min_membership_years
        ):
            return False
        if self.trainer is not None and person.is_trainer != self.trainer:
            return False
        if self.honorary is not None and person.is_honorary != self.honorary:
            return False
        return True

    def share(self, rank: int) -> Fraction:
        """The fraction to pay at the given rank, starting at 0"""
        percentage = self.percentages[min(rank, len(self.percentages) - 1)]
        return Fraction(percentage) / 100

    @staticmethod
    def from_row(row: DiscountRule) -> "Rule":
        values = {f.name: getattr(row, f.name) for f in fields(Rule)}
        values["percentages"] = parse_percentages(row.percentages)
        return Rule(**values)

    def to_row(self, row: Optional[DiscountRule] = None) -> DiscountRule:
        """Writes the rule (except for its id) into the given or a new row"""
        row = DiscountRule() if row is None else row
        for f in fields(Rule):
            if f.name != "id":
                setattr(row, f.name, getattr(self, f.name))
        row.percentages = format_percentages(self.percentages)
        return row


def parse_percentages(text: str) -> Tuple[Decimal, ...]:
    """Parses a comma-separated list of percentages between 0 and 100"""
    try:
        values = tuple(Decimal(x.strip().rstrip("%").strip()) for x in text.split(","))
    except InvalidOperation:
        raise ValueError("Not a list of percentages: '{}'".format(text))

    if not all(x.is_finite() and 0 <= x <= 100 for x in values):
        raise ValueError("Percentages must lie between 0 and 100: '{}'".format(text))

    return values


def format_percentages(values: Sequence[Decimal]) -> str:
    return ",".join("{:f}".format(x) for x in values)


def load_rules(session: Session) -> List[Rule]:
    rows = session.scalars(select(DiscountRule).order_by(DiscountRule.id))
    return [Rule.from_row(row) for row in rows]


def save_rules(session: Session, loaded: Sequence[Rule], rules: Sequence[Rule]):
    """Stores the changes leading from the loaded rules to the given ones, keeping
    rules that were added or left untouched elsewhere in between. New rules have
    no id."""
    before = {rule.id: rule for rule in loaded}
    kept = {rule.id for rule in rules}
    changed = [r for r in rules if r.id is None or before.get(r.id) != r]

    for row in session.scalars(select(DiscountRule)):
        if row.id in before and row.id not in kept:
            session.delete(row)
    session.flush()

    rows = [
        None if rule.id is None else session.get(DiscountRule, rule.id)
        for rule in changed
    ]
    # Names are unique, so make way first in case rules swap theirs
    for row in rows:
        if row is not None:
            row.name = "~renaming {}".format(row.id)
    session.flush()

    for rule, row in zip(changed, rows):
        if row is None:
            session.add(rule.to_row())
        else:
            rule.to_row(row)


def get_assigned_rule_ids(session: Session, member_id: Optional[int]) -> FrozenSet[int]:
    if member_id is None:
        return frozenset()

    return frozenset(
        session.scalars(
            select(MemberDiscount.rule_id).where(MemberDiscount.member_id == member_id)
        )
    )


def legacy_discount_rules() -> List[DiscountRule]:
    """The discounts that used to be built into memmer, which the migrations turn
    into rules for databases already in use"""

    def percentages(*values: int) -> Tuple[Decimal, ...]:
        return tuple(Decimal(x) for x in values)

    family = Rule(
        name="Family discount",
        rank_by=RankBy.Family,
        percentages=percentages(100, 100, 50, 50, 100),
        min_children=2,
        min_adults=2,
        ranked_adults=2,
    )
    rules = [
        Rule(
            name="Further sessions",
            group_name="Sessions",
            rank_by=RankBy.Sessions,
            percentages=percentages(100, 75, 0),
            base_fee=False,
        ),
        Rule(
            name="Sibling discount",
            rank_by=RankBy.Family,
            percentages=percentages(100, 50),
            min_children=2,
            max_adults=1,
            ranked_adults=0,
        ),
        family,
        replace(
            family,
            name="Family discount (further children)",
            percentages=percentages(100, 100, 100, 100, 0),
            max_age=CHILD_AGE_LIMIT - 1,
        ),
        Rule(
            name="Honorary members",
            group_name="Honorary",
            percentages=percentages(0),
            fixed_sessions=False,
            hourly_sessions=False,
            honorary=True,
        ),
    ]

    return [rule.to_row() for rule in rules]


def family_rank(rule: Rule, family: Sequence[FamilyMember]) -> Optional[int]:
    """The rank of the last member of ``family`` under the given rule, or None if
    the rule doesn't concern them"""
    children = [i for i, x in enumerate(family) if x.is_child]
    adults = [i for i, x in enumerate(family) if not x.is_child]

    if rule.min_children is not None and len(children) < rule.min_children:
        return None
    if rule.min_adults is not None and len(adults) < rule.min_adults:
        return None
    if rule.max_adults is not None and len(adults) > rule.max_adults:
        return None

    def order(index: int):
        # Highest fee first. Adults go before children with the same fee, which
        # leaves the further discounts to the children; then the lowest id wins,
        # with never-saved members last.
        current = family[index]
        member_id = current.member_id
        return (-current.fee, current.is_child, member_id is None, member_id or 0)

    adults = sorted(adults, key=order)
    if rule.ranked_adults is not None:
        adults = adults[: rule.ranked_adults]

    ranked = sorted(children + adults, key=order)
    member = len(family) - 1

    return ranked.index(member) if member in ranked else None


def _hour_share(rule: Rule, start: Fraction, duration: Fraction) -> Fraction:
    """The average share of the hours from ``start`` to ``start + duration``"""
    end = start + duration
    total = Fraction(0)
    for hour in range(math.floor(start), math.ceil(end)):
        total += (min(end, hour + 1) - max(start, hour)) * rule.share(hour)

    return total / duration


def _rule_shares(
    rule: Rule,
    parts: Sequence[FeePart],
    rank_in_family: Callable[[Rule], Optional[int]],
) -> Dict[int, Fraction]:
    """The shares to pay under one rule, by index of the part"""
    indices = [i for i, part in enumerate(parts) if rule.applies_to(part.kind)]

    if rule.rank_by == RankBy.Sessions:
        indices.sort(key=lambda i: (parts[i].fee, parts[i].name), reverse=True)
        return {i: rule.share(rank) for rank, i in enumerate(indices)}

    if rule.rank_by == RankBy.Hours:
        indices.sort(key=lambda i: (parts[i].hours, parts[i].name), reverse=True)
        shares = {}
        start = Fraction(0)
        for i in indices:
            duration = Fraction(parts[i].hours or 0)
            if duration > 0:
                shares[i] = _hour_share(rule, start, duration)
                start += duration
        return shares

    if rule.rank_by == RankBy.Family:
        rank = rank_in_family(rule)
        return {} if rank is None else {i: rule.share(rank) for i in indices}

    return {i: rule.share(0) for i in indices}


@dataclass
class PartDiscount:
    """What is to be paid of one part of the fee"""

    # Combined share of all matching rules
    share: Fraction = Fraction(1)
    # The same, split into the rules covering the whole fee and the others. Only
    # meaningful if the two don't compete within a group.
    whole_share: Fraction = Fraction(1)
    part_share: Fraction = Fraction(1)
    competing: bool = False
    # Names of the rules that reduced this part
    applied: List[str] = field(default_factory=list)


def _combine(matches: Sequence[Tuple[Rule, Fraction]]) -> Tuple[Fraction, List[str]]:
    """Cheapest rule per group, multiplied over the groups"""
    best: Dict[str, Tuple[Fraction, str]] = {}
    for rule, share in matches:
        if share < best.get(rule.group_name, (Fraction(1), ""))[0]:
            best[rule.group_name] = (share, rule.name)

    product = Fraction(1)
    for share, _ in best.values():
        product *= share

    return product, [name for _, name in best.values()]


def evaluate_rules(
    rules: Sequence[Rule],
    person: Person,
    parts: Sequence[FeePart],
    rank_in_family: Callable[[Rule], Optional[int]],
) -> List[PartDiscount]:
    """The discount of each of the given fee parts"""
    matches: List[List[Tuple[Rule, Fraction]]] = [[] for _ in parts]

    for rule in rules:
        if not rule.accepts(person):
            continue
        for index, share in _rule_shares(rule, parts, rank_in_family).items():
            matches[index].append((rule, share))

    discounts = []
    for current in matches:
        whole = [(r, s) for r, s in current if r.covers_whole_fee]
        partial = [(r, s) for r, s in current if not r.covers_whole_fee]
        share, applied = _combine(current)
        discounts.append(
            PartDiscount(
                share=share,
                whole_share=_combine(whole)[0],
                part_share=_combine(partial)[0],
                competing=bool(
                    {r.group_name for r, _ in whole}
                    & {r.group_name for r, _ in partial}
                ),
                applied=applied,
            )
        )

    return discounts

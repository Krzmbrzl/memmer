# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""What changing the discount rules would do to the members' monthly fees"""

from typing import List, Sequence

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from memmer.orm import Member

from .discounts import Rule
from .fees import evaluate_monthly_fee


@dataclass
class FeeChange:
    """A member whose monthly fee would change"""

    member_id: int
    name: str
    before: Decimal
    after: Decimal
    # Names of the rules reducing the fee
    rules_before: List[str]
    rules_after: List[str]
    # Whether the member takes part in the collection (has a SEPA mandate)
    collected: bool

    @property
    def difference(self) -> Decimal:
        return self.after - self.before


@dataclass
class FeePreview:
    # Monthly fees of one collection, without one-time fees
    total_before: Decimal = Decimal(0)
    total_after: Decimal = Decimal(0)
    changes: List[FeeChange] = field(default_factory=list)

    @property
    def difference(self) -> Decimal:
        return self.total_after - self.total_before

    @property
    def paying_more(self) -> int:
        return sum(1 for change in self.changes if change.difference > 0)

    @property
    def paying_less(self) -> int:
        return sum(1 for change in self.changes if change.difference < 0)


def preview_rule_changes(
    session: Session,
    old_rules: Sequence[Rule],
    new_rules: Sequence[Rule],
    collection_date: date,
) -> FeePreview:
    """Compares the monthly fees under both sets of rules on the given date"""
    members = session.scalars(
        select(Member)
        .options(selectinload(Member.participating_sessions))
        .options(selectinload(Member.trained_sessions))
        .order_by(Member.last_name, Member.first_name, Member.id)
    ).all()

    preview = FeePreview()
    for member in members:
        before, after = (
            evaluate_monthly_fee(
                session, member, target_date=collection_date, rules=rules
            )
            for rules in (old_rules, new_rules)
        )
        # As in the tally
        collected = member.sepa_mandate_date is not None

        if collected:
            preview.total_before += before.total
            preview.total_after += after.total

        if before.total != after.total:
            preview.changes.append(
                FeeChange(
                    member_id=member.id,
                    name="{}, {}".format(member.last_name, member.first_name),
                    before=before.total,
                    after=after.total,
                    rules_before=before.applied_rules,
                    rules_after=after.applied_rules,
                    collected=collected,
                )
            )

    return preview

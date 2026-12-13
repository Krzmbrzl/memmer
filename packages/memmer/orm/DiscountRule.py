# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from typing import Optional

import enum

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from .Base import Base


class RankBy(enum.Enum):
    """What a rule's percentages are counted along"""

    Nothing = 0
    Sessions = 1
    Hours = 2
    Family = 3


class DiscountRule(Base):
    """A club's discount rule. See memmer.queries.discounts for the semantics."""

    __tablename__ = "discount_rules"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(unique=True)
    group_name: Mapped[str]
    rank_by: Mapped[RankBy]
    # Comma-separated percentages to pay, by rank
    percentages: Mapped[str]

    # The parts of the fee the rule reduces
    base_fee: Mapped[bool]
    fixed_sessions: Mapped[bool]
    hourly_sessions: Mapped[bool]

    # Conditions; unset ones don't restrict anything
    assigned_only: Mapped[bool]
    min_age: Mapped[Optional[int]]
    max_age: Mapped[Optional[int]]
    min_membership_years: Mapped[Optional[int]]
    trainer: Mapped[Optional[bool]]
    honorary: Mapped[Optional[bool]]

    # Only used when ranking by family
    min_children: Mapped[Optional[int]]
    min_adults: Mapped[Optional[int]]
    max_adults: Mapped[Optional[int]]
    ranked_adults: Mapped[Optional[int]]

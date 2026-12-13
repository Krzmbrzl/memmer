# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from .Base import Base
from .DiscountRule import DiscountRule
from .Member import Member


class MemberDiscount(Base):
    """Assigns a discount rule to a member"""

    __tablename__ = "member_discounts"

    member_id: Mapped[int] = mapped_column(
        ForeignKey(Member.id, onupdate="CASCADE", ondelete="CASCADE"), primary_key=True
    )
    rule_id: Mapped[int] = mapped_column(
        ForeignKey(DiscountRule.id, onupdate="CASCADE", ondelete="CASCADE"),
        primary_key=True,
    )

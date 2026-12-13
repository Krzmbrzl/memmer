# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from typing import List, Optional

from decimal import Decimal

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import relationship
from sqlalchemy.orm import mapped_column
from sqlalchemy import CheckConstraint

from .Base import Base


class Session(Base):
    __tablename__ = "sessions"
    __table_args__ = (
        CheckConstraint(
            "(membership_fee IS NULL) <> (duration IS NULL)",
            name="ck_sessions_fee_or_duration",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(unique=True)
    # Exactly one of the two is set: a fixed monthly fee or, for sessions charged
    # by the hour, the length of the weekly lesson in hours
    membership_fee: Mapped[Optional[Decimal]]
    duration: Mapped[Optional[Decimal]]

    # Relations
    members: Mapped[List["Member"]] = relationship(  # type:ignore
        back_populates="participating_sessions",
        secondary="participations",
        passive_deletes=True,
    )
    trainers: Mapped[List["Member"]] = relationship(  # type: ignore
        back_populates="trained_sessions", secondary="trainers", passive_deletes=True
    )

    def __str__(self):
        return self.name

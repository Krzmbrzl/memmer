"""Sessions can be charged by the hour

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-13 16:00:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_CONSTRAINT = "ck_sessions_fee_or_duration"
_HOURLY_FEE = "Hourly fee"


def _decimal():
    return sa.Numeric().with_variant(sa.Numeric(10, 2), "mysql", "mariadb")


def upgrade() -> None:
    with op.batch_alter_table("sessions") as batch_op:
        batch_op.add_column(sa.Column("duration", _decimal()))
        batch_op.alter_column("membership_fee", existing_type=_decimal(), nullable=True)
        batch_op.create_check_constraint(
            _CONSTRAINT, "(membership_fee IS NULL) <> (duration IS NULL)"
        )

    fixed_costs = sa.table(
        "fixedcosts", sa.column("name", sa.String), sa.column("cost", sa.Integer)
    )
    query = sa.select(fixed_costs.c.name).where(fixed_costs.c.name == _HOURLY_FEE)
    if op.get_bind().execute(query).first() is None:
        op.execute(fixed_costs.insert().values(name=_HOURLY_FEE, cost=0))


def downgrade() -> None:
    # Keep what hourly sessions cost at the moment. The rate itself stays, as it
    # does no harm and upgrading again needs it.
    # SQLite calculates with floats; the tiny offset makes it round halves up
    op.execute(
        sa.text(
            "UPDATE sessions SET membership_fee = ROUND(duration * COALESCE("
            "(SELECT cost FROM fixedcosts WHERE name = :name), 0) + 0.000001, 2), "
            "duration = NULL WHERE duration IS NOT NULL"
        ).bindparams(name=_HOURLY_FEE)
    )

    with op.batch_alter_table("sessions") as batch_op:
        batch_op.drop_constraint(_CONSTRAINT, type_="check")
        batch_op.drop_column("duration")
        batch_op.alter_column(
            "membership_fee", existing_type=_decimal(), nullable=False
        )

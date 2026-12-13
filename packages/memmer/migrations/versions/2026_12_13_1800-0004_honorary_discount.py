"""Honorary membership is a discount assigned to members

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-13 18:00:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_RULE_NAME = "Honorary members"

_members = sa.table(
    "members", sa.column("id", sa.Integer), sa.column("is_honorary_member", sa.Boolean)
)
_rules = sa.table(
    "discount_rules",
    sa.column("id", sa.Integer),
    sa.column("name", sa.String),
    sa.column("assigned_only", sa.Boolean),
    sa.column("honorary", sa.Boolean),
)
_assignments = sa.table(
    "member_discounts",
    sa.column("member_id", sa.Integer),
    sa.column("rule_id", sa.Integer),
)

_honorary_members = sa.select(_members.c.id).where(_members.c.is_honorary_member)


def upgrade() -> None:
    # Rules for honorary members get assigned to them instead. Rules excluding
    # them can't be expressed this way and merely lose that condition.
    query = sa.select(_rules.c.id, _rules.c.assigned_only).where(_rules.c.honorary)
    for rule_id, assigned_only in op.get_bind().execute(query).all():
        if assigned_only:
            op.execute(
                _assignments.delete().where(
                    _assignments.c.rule_id == rule_id,
                    _assignments.c.member_id.not_in(_honorary_members),
                )
            )
        else:
            op.execute(
                _assignments.insert().from_select(
                    ["member_id", "rule_id"],
                    _honorary_members.add_columns(sa.literal(rule_id)),
                )
            )
            op.execute(
                _rules.update().where(_rules.c.id == rule_id).values(assigned_only=True)
            )

    op.drop_column("discount_rules", "honorary")
    op.drop_column("members", "is_honorary_member")


def downgrade() -> None:
    op.add_column(
        "members",
        sa.Column(
            "is_honorary_member",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column("discount_rules", sa.Column("honorary", sa.Boolean()))

    # Only the name tells which discount stands for honorary membership
    rule_ids = sa.select(_rules.c.id).where(_rules.c.name == _RULE_NAME)
    assigned = sa.select(_assignments.c.member_id).where(
        _assignments.c.rule_id.in_(rule_ids)
    )
    op.execute(
        _members.update()
        .where(_members.c.id.in_(assigned))
        .values(is_honorary_member=True)
    )
    op.execute(_assignments.delete().where(_assignments.c.rule_id.in_(rule_ids)))
    op.execute(
        _rules.update()
        .where(_rules.c.name == _RULE_NAME)
        .values(honorary=True, assigned_only=False)
    )

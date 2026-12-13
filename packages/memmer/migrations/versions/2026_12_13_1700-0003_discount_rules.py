"""Discount rules are configurable

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-13 17:00:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _string():
    return sa.String().with_variant(sa.String(255), "mysql", "mariadb")


def _rank_by():
    return sa.Enum("Nothing", "Sessions", "Hours", "Family", name="rankby")


def _rule(name, group, rank_by, percentages, **kwargs):
    rule = dict(
        name=name,
        group_name=group,
        rank_by=rank_by,
        percentages=percentages,
        base_fee=True,
        fixed_sessions=True,
        hourly_sessions=True,
        assigned_only=False,
        min_age=None,
        max_age=None,
        min_membership_years=None,
        trainer=None,
        honorary=None,
        min_children=None,
        min_adults=None,
        max_adults=None,
        ranked_adults=None,
    )
    rule.update(kwargs)
    return rule


# The discounts that used to be built into memmer
_FAMILY = dict(min_children=2, min_adults=2, ranked_adults=2)
_LEGACY_RULES = [
    _rule("Further sessions", "Sessions", "Sessions", "100,75,0", base_fee=False),
    _rule(
        "Sibling discount",
        "General",
        "Family",
        "100,50",
        min_children=2,
        max_adults=1,
        ranked_adults=0,
    ),
    _rule("Family discount", "General", "Family", "100,100,50,50,100", **_FAMILY),
    _rule(
        "Family discount (further children)",
        "General",
        "Family",
        "100,100,100,100,0",
        max_age=17,
        **_FAMILY,
    ),
    _rule(
        "Honorary members",
        "Honorary",
        "Nothing",
        "0",
        fixed_sessions=False,
        hourly_sessions=False,
        honorary=True,
    ),
]


def upgrade() -> None:
    rules = op.create_table(
        "discount_rules",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", _string(), nullable=False, unique=True),
        sa.Column("group_name", _string(), nullable=False),
        sa.Column("rank_by", _rank_by(), nullable=False),
        sa.Column("percentages", _string(), nullable=False),
        sa.Column("base_fee", sa.Boolean(), nullable=False),
        sa.Column("fixed_sessions", sa.Boolean(), nullable=False),
        sa.Column("hourly_sessions", sa.Boolean(), nullable=False),
        sa.Column("assigned_only", sa.Boolean(), nullable=False),
        sa.Column("min_age", sa.Integer()),
        sa.Column("max_age", sa.Integer()),
        sa.Column("min_membership_years", sa.Integer()),
        sa.Column("trainer", sa.Boolean()),
        sa.Column("honorary", sa.Boolean()),
        sa.Column("min_children", sa.Integer()),
        sa.Column("min_adults", sa.Integer()),
        sa.Column("max_adults", sa.Integer()),
        sa.Column("ranked_adults", sa.Integer()),
    )
    op.create_table(
        "member_discounts",
        sa.Column(
            "member_id",
            sa.Integer(),
            sa.ForeignKey("members.id", onupdate="CASCADE", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "rule_id",
            sa.Integer(),
            sa.ForeignKey("discount_rules.id", onupdate="CASCADE", ondelete="CASCADE"),
            primary_key=True,
        ),
    )

    # Clubs that already use the database keep their fees. New databases start
    # without any discounts.
    if _database_in_use():
        op.bulk_insert(rules, _LEGACY_RULES)


def _database_in_use() -> bool:
    fixed_costs = sa.table("fixedcosts", sa.column("name", sa.String))
    members = sa.table("members", sa.column("id", sa.Integer))
    queries = (
        # An earlier migration adds the hourly fee to new databases, too
        sa.select(fixed_costs.c.name).where(fixed_costs.c.name != "Hourly fee"),
        sa.select(members.c.id),
    )

    bind = op.get_bind()
    return any(bind.execute(query.limit(1)).first() is not None for query in queries)


def downgrade() -> None:
    # Older versions have these discounts built in
    op.drop_table("member_discounts")
    op.drop_table("discount_rules")
    _rank_by().drop(op.get_bind(), checkfirst=True)

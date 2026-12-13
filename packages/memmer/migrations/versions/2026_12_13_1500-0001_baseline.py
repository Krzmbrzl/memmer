"""Schema as of the introduction of migrations

Revision ID: 0001
Revises:
Create Date: 2026-12-13 15:00:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mysql import MEDIUMBLOB


# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_MYSQL = ("mysql", "mariadb")


def _string():
    return sa.String().with_variant(sa.String(255), *_MYSQL)


def _decimal():
    return sa.Numeric().with_variant(sa.Numeric(10, 2), *_MYSQL)


def _id():
    return sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True)


def _reference(name: str, target: str, **kwargs):
    return sa.Column(
        name,
        sa.Integer(),
        sa.ForeignKey(target, onupdate="CASCADE", ondelete="CASCADE"),
        nullable=False,
        **kwargs,
    )


def upgrade() -> None:
    # Databases created before migrations were introduced already have (most of)
    # these tables. Only create what is missing.
    existing = set(sa.inspect(op.get_bind()).get_table_names())

    def create_table(name, *elements):
        if name not in existing:
            op.create_table(name, *elements)

    create_table(
        "members",
        _id(),
        sa.Column("first_name", _string(), nullable=False),
        sa.Column("last_name", _string(), nullable=False),
        sa.Column("birthday", sa.Date(), nullable=False),
        sa.Column(
            "gender",
            sa.Enum("Male", "Female", "Diverse", name="gender"),
            nullable=False,
        ),
        sa.Column("street", _string(), nullable=False),
        sa.Column("street_number", _string(), nullable=False),
        sa.Column("postal_code", _string(), nullable=False),
        sa.Column("city", _string(), nullable=False),
        sa.Column("phone_number", _string()),
        sa.Column("email_address", _string()),
        sa.Column("iban", _string()),
        sa.Column("bic", _string()),
        sa.Column("account_owner", _string()),
        sa.Column("sepa_mandate_date", sa.Date()),
        sa.Column("entry_date", sa.Date(), nullable=False),
        sa.Column("exit_date", sa.Date()),
        sa.Column("is_honorary_member", sa.Boolean(), nullable=False),
        sa.CheckConstraint("iban IS NOT NULL OR sepa_mandate_date IS NULL"),
        sa.CheckConstraint("bic IS NOT NULL OR sepa_mandate_date IS NULL"),
        sa.CheckConstraint("account_owner IS NOT NULL OR sepa_mandate_date IS NULL"),
    )
    create_table(
        "sessions",
        _id(),
        sa.Column("name", _string(), nullable=False, unique=True),
        sa.Column("membership_fee", _decimal(), nullable=False),
    )
    create_table(
        "fixedcosts",
        _id(),
        sa.Column("name", _string(), nullable=False, unique=True),
        sa.Column("cost", _decimal(), nullable=False),
    )
    create_table(
        "settings",
        sa.Column("name", _string(), primary_key=True),
        sa.Column(
            "value",
            sa.String().with_variant(sa.Text(), *_MYSQL),
            nullable=False,
        ),
    )
    create_table(
        "tallies",
        _id(),
        sa.Column("creation_time", sa.DateTime(), nullable=False),
        sa.Column("collection_date", sa.Date(), nullable=False),
        sa.Column("total_amount", _decimal(), nullable=False),
        sa.Column(
            "compressed_contents",
            sa.LargeBinary().with_variant(MEDIUMBLOB(), *_MYSQL),
            nullable=False,
        ),
    )
    create_table(
        "participations",
        _reference("member_id", "members.id", primary_key=True),
        _reference("session_id", "sessions.id", primary_key=True),
        sa.Column("since", sa.Date(), nullable=False),
        sa.Column("until", sa.Date()),
    )
    create_table(
        "trainers",
        _reference("member_id", "members.id", primary_key=True),
        _reference("session_id", "sessions.id", primary_key=True),
    )
    create_table(
        "relations",
        _reference("first_id", "members.id", primary_key=True),
        _reference("second_id", "members.id", primary_key=True),
    )
    create_table(
        "onetimecosts",
        _id(),
        _reference("member_id", "members.id"),
        sa.Column("reason", _string(), nullable=False),
        sa.Column("amount", _decimal(), nullable=False),
    )
    create_table(
        "archived_onetimecosts",
        _id(),
        _reference("member_id", "members.id"),
        sa.Column("reason", _string(), nullable=False),
        sa.Column("amount", _decimal(), nullable=False),
        sa.Column("billed", sa.DateTime(), nullable=False),
    )
    create_table(
        "feeoverrides",
        _reference("member_id", "members.id", primary_key=True, autoincrement=False),
        sa.Column("amount", _decimal(), nullable=False),
    )


def downgrade() -> None:
    raise NotImplementedError("Downgrading further would delete all data")

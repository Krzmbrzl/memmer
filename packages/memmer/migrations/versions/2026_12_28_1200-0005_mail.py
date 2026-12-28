"""Outbox for mails to members

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-28 12:00:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _string():
    return sa.String().with_variant(sa.String(255), "mysql", "mariadb")


def _text():
    return sa.String().with_variant(sa.Text(), "mysql", "mariadb")


def upgrade() -> None:
    op.create_table(
        "mail_messages",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("kind", _string(), nullable=False),
        sa.Column(
            "member_id",
            sa.Integer(),
            sa.ForeignKey("members.id", onupdate="CASCADE", ondelete="SET NULL"),
        ),
        sa.Column("recipient", _string()),
        sa.Column("recipient_name", _text(), nullable=False),
        sa.Column("subject", _text(), nullable=False),
        sa.Column("body", _text(), nullable=False),
        sa.Column("status", _string(), nullable=False),
        sa.Column("batch_id", _string()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("finished_at", sa.DateTime()),
        sa.Column("error", _text()),
    )


def downgrade() -> None:
    op.drop_table("mail_messages")

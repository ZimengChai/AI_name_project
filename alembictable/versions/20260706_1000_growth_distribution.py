"""add growth and distribution module

Revision ID: 20260706_1000
Revises: 20260705_1505
Create Date: 2026-07-06 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260706_1000"
down_revision: Union[str, None] = "20260705_1505"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_wallet",
        sa.Column("bonus_balance", sa.Integer(), nullable=True),
    )
    op.execute("UPDATE user_wallet SET bonus_balance = 0 WHERE bonus_balance IS NULL")
    op.alter_column("user_wallet", "bonus_balance", nullable=False)

    op.create_table(
        "user_invite_codes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("invite_code", sa.String(length=32), nullable=False),
        sa.Column("is_distributor", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], name=op.f("fk_user_invite_codes_user_id_user")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_invite_codes")),
        sa.UniqueConstraint("invite_code", name=op.f("uq_user_invite_codes_invite_code")),
        sa.UniqueConstraint("user_id", name=op.f("uq_user_invite_codes_user_id")),
    )
    op.create_index(op.f("ix_user_invite_codes_invite_code"), "user_invite_codes", ["invite_code"], unique=False)
    op.create_index(op.f("ix_user_invite_codes_user_id"), "user_invite_codes", ["user_id"], unique=False)
    op.execute(
        """
        INSERT INTO user_invite_codes (user_id, invite_code, is_distributor, created_at)
        SELECT u.id, 'AI' || upper(substr(md5(CAST(u.id AS TEXT) || u.email), 1, 8)), 0, CURRENT_TIMESTAMP
        FROM "user" AS u
        WHERE NOT EXISTS (
            SELECT 1 FROM user_invite_codes AS c WHERE c.user_id = u.id
        )
        """
    )

    op.create_table(
        "invite_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("inviter_id", sa.Integer(), nullable=False),
        sa.Column("invitee_id", sa.Integer(), nullable=False),
        sa.Column("invite_code", sa.String(length=32), nullable=False),
        sa.Column("is_distributor", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["invitee_id"], ["user.id"], name=op.f("fk_invite_records_invitee_id_user")),
        sa.ForeignKeyConstraint(["inviter_id"], ["user.id"], name=op.f("fk_invite_records_inviter_id_user")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_invite_records")),
        sa.UniqueConstraint("invitee_id", name="uq_invite_records_invitee_id"),
    )
    op.create_index(op.f("ix_invite_records_invite_code"), "invite_records", ["invite_code"], unique=False)
    op.create_index(op.f("ix_invite_records_invitee_id"), "invite_records", ["invitee_id"], unique=False)
    op.create_index(op.f("ix_invite_records_inviter_id"), "invite_records", ["inviter_id"], unique=False)

    op.create_table(
        "reward_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("reward_type", sa.String(length=20), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=80), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], name=op.f("fk_reward_records_user_id_user")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reward_records")),
    )
    op.create_index(op.f("ix_reward_records_reward_type"), "reward_records", ["reward_type"], unique=False)
    op.create_index(op.f("ix_reward_records_source"), "reward_records", ["source"], unique=False)
    op.create_index(op.f("ix_reward_records_user_id"), "reward_records", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_reward_records_user_id"), table_name="reward_records")
    op.drop_index(op.f("ix_reward_records_source"), table_name="reward_records")
    op.drop_index(op.f("ix_reward_records_reward_type"), table_name="reward_records")
    op.drop_table("reward_records")

    op.drop_index(op.f("ix_invite_records_inviter_id"), table_name="invite_records")
    op.drop_index(op.f("ix_invite_records_invitee_id"), table_name="invite_records")
    op.drop_index(op.f("ix_invite_records_invite_code"), table_name="invite_records")
    op.drop_table("invite_records")

    op.drop_index(op.f("ix_user_invite_codes_user_id"), table_name="user_invite_codes")
    op.drop_index(op.f("ix_user_invite_codes_invite_code"), table_name="user_invite_codes")
    op.drop_table("user_invite_codes")

    op.drop_column("user_wallet", "bonus_balance")

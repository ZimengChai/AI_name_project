"""add inspiration vote module

Revision ID: 20260705_1438
Revises: 36736599c2da
Create Date: 2026-07-05 14:38:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260705_1438"
down_revision: Union[str, None] = "36736599c2da"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "inspiration_work",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=100), nullable=False),
        sa.Column("category", sa.String(length=20), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_time", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], name=op.f("fk_inspiration_work_user_id_user")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_inspiration_work")),
    )
    op.create_index(op.f("ix_inspiration_work_user_id"), "inspiration_work", ["user_id"], unique=False)

    op.create_table(
        "inspiration_candidate",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("work_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("reference", sa.Text(), nullable=True),
        sa.Column("moral", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["work_id"],
            ["inspiration_work.id"],
            name=op.f("fk_inspiration_candidate_work_id_inspiration_work"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_inspiration_candidate")),
    )
    op.create_index(
        op.f("ix_inspiration_candidate_work_id"),
        "inspiration_candidate",
        ["work_id"],
        unique=False,
    )

    op.create_table(
        "inspiration_vote",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("work_id", sa.Integer(), nullable=False),
        sa.Column("candidate_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("created_time", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["inspiration_candidate.id"],
            name=op.f("fk_inspiration_vote_candidate_id_inspiration_candidate"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            name=op.f("fk_inspiration_vote_user_id_user"),
        ),
        sa.ForeignKeyConstraint(
            ["work_id"],
            ["inspiration_work.id"],
            name=op.f("fk_inspiration_vote_work_id_inspiration_work"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_inspiration_vote")),
        sa.UniqueConstraint("work_id", "user_id", name="uq_inspiration_vote_work_user"),
    )
    op.create_index(op.f("ix_inspiration_vote_candidate_id"), "inspiration_vote", ["candidate_id"], unique=False)
    op.create_index(op.f("ix_inspiration_vote_user_id"), "inspiration_vote", ["user_id"], unique=False)
    op.create_index(op.f("ix_inspiration_vote_work_id"), "inspiration_vote", ["work_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_inspiration_vote_work_id"), table_name="inspiration_vote")
    op.drop_index(op.f("ix_inspiration_vote_user_id"), table_name="inspiration_vote")
    op.drop_index(op.f("ix_inspiration_vote_candidate_id"), table_name="inspiration_vote")
    op.drop_table("inspiration_vote")
    op.drop_index(op.f("ix_inspiration_candidate_work_id"), table_name="inspiration_candidate")
    op.drop_table("inspiration_candidate")
    op.drop_index(op.f("ix_inspiration_work_user_id"), table_name="inspiration_work")
    op.drop_table("inspiration_work")

"""add account deletion and customer feedback

Revision ID: 20260706_1020
Revises: 20260706_1010
Create Date: 2026-07-06 17:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260706_1020"
down_revision: Union[str, None] = "20260706_1010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("user", sa.Column("account_status", sa.String(length=30), nullable=True))
    op.add_column("user", sa.Column("deletion_requested_at", sa.DateTime(), nullable=True))
    op.add_column("user", sa.Column("is_admin", sa.Integer(), nullable=True))
    op.execute("UPDATE \"user\" SET account_status = 'active' WHERE account_status IS NULL")
    op.execute("UPDATE \"user\" SET is_admin = 0 WHERE is_admin IS NULL")
    op.alter_column("user", "account_status", nullable=False)
    op.alter_column("user", "is_admin", nullable=False)

    op.create_table(
        "customer_feedback",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("images", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("resolved_at", sa.DateTime(), nullable=True),
        sa.Column("resolved_by", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["resolved_by"], ["user.id"], name=op.f("fk_customer_feedback_resolved_by_user")),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], name=op.f("fk_customer_feedback_user_id_user")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_customer_feedback")),
    )
    op.create_index(op.f("ix_customer_feedback_status"), "customer_feedback", ["status"], unique=False)
    op.create_index(op.f("ix_customer_feedback_user_id"), "customer_feedback", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_customer_feedback_user_id"), table_name="customer_feedback")
    op.drop_index(op.f("ix_customer_feedback_status"), table_name="customer_feedback")
    op.drop_table("customer_feedback")

    op.drop_column("user", "is_admin")
    op.drop_column("user", "deletion_requested_at")
    op.drop_column("user", "account_status")

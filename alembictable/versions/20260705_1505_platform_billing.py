"""add platform billing module

Revision ID: 20260705_1505
Revises: 20260705_1438
Create Date: 2026-07-05 15:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260705_1505"
down_revision: Union[str, None] = "20260705_1438"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_wallet",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("balance_cents", sa.Integer(), nullable=False),
        sa.Column("updated_time", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], name=op.f("fk_user_wallet_user_id_user")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_wallet")),
        sa.UniqueConstraint("user_id", name=op.f("uq_user_wallet_user_id")),
    )
    op.create_index(op.f("ix_user_wallet_user_id"), "user_wallet", ["user_id"], unique=False)

    op.create_table(
        "platform_order",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("order_no", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("order_type", sa.String(length=20), nullable=False),
        sa.Column("plan_code", sa.String(length=40), nullable=True),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("payment_channel", sa.String(length=40), nullable=True),
        sa.Column("created_time", sa.DateTime(), nullable=False),
        sa.Column("paid_time", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], name=op.f("fk_platform_order_user_id_user")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_platform_order")),
        sa.UniqueConstraint("order_no", name=op.f("uq_platform_order_order_no")),
    )
    op.create_index(op.f("ix_platform_order_user_id"), "platform_order", ["user_id"], unique=False)

    op.create_table(
        "balance_transaction",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=True),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("balance_after_cents", sa.Integer(), nullable=False),
        sa.Column("transaction_type", sa.String(length=30), nullable=False),
        sa.Column("description", sa.String(length=200), nullable=True),
        sa.Column("created_time", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["order_id"], ["platform_order.id"], name=op.f("fk_balance_transaction_order_id_platform_order")),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], name=op.f("fk_balance_transaction_user_id_user")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_balance_transaction")),
    )
    op.create_index(op.f("ix_balance_transaction_order_id"), "balance_transaction", ["order_id"], unique=False)
    op.create_index(op.f("ix_balance_transaction_user_id"), "balance_transaction", ["user_id"], unique=False)

    op.create_table(
        "user_plan_entitlement",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("plan_code", sa.String(length=40), nullable=False),
        sa.Column("remaining_name_calls", sa.Integer(), nullable=True),
        sa.Column("remaining_image_calls", sa.Integer(), nullable=True),
        sa.Column("unlimited", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_time", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["order_id"], ["platform_order.id"], name=op.f("fk_user_plan_entitlement_order_id_platform_order")),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], name=op.f("fk_user_plan_entitlement_user_id_user")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_plan_entitlement")),
    )
    op.create_index(op.f("ix_user_plan_entitlement_order_id"), "user_plan_entitlement", ["order_id"], unique=False)
    op.create_index(op.f("ix_user_plan_entitlement_plan_code"), "user_plan_entitlement", ["plan_code"], unique=False)
    op.create_index(op.f("ix_user_plan_entitlement_user_id"), "user_plan_entitlement", ["user_id"], unique=False)

    op.create_table(
        "api_usage_record",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("call_type", sa.String(length=30), nullable=False),
        sa.Column("endpoint", sa.String(length=100), nullable=False),
        sa.Column("billing_type", sa.String(length=20), nullable=False),
        sa.Column("plan_code", sa.String(length=40), nullable=True),
        sa.Column("entitlement_id", sa.Integer(), nullable=True),
        sa.Column("request_summary", sa.Text(), nullable=True),
        sa.Column("created_time", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["entitlement_id"], ["user_plan_entitlement.id"], name=op.f("fk_api_usage_record_entitlement_id_user_plan_entitlement")),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], name=op.f("fk_api_usage_record_user_id_user")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_api_usage_record")),
    )
    op.create_index(op.f("ix_api_usage_record_call_type"), "api_usage_record", ["call_type"], unique=False)
    op.create_index(op.f("ix_api_usage_record_user_id"), "api_usage_record", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_api_usage_record_user_id"), table_name="api_usage_record")
    op.drop_index(op.f("ix_api_usage_record_call_type"), table_name="api_usage_record")
    op.drop_table("api_usage_record")
    op.drop_index(op.f("ix_user_plan_entitlement_user_id"), table_name="user_plan_entitlement")
    op.drop_index(op.f("ix_user_plan_entitlement_plan_code"), table_name="user_plan_entitlement")
    op.drop_index(op.f("ix_user_plan_entitlement_order_id"), table_name="user_plan_entitlement")
    op.drop_table("user_plan_entitlement")
    op.drop_index(op.f("ix_balance_transaction_user_id"), table_name="balance_transaction")
    op.drop_index(op.f("ix_balance_transaction_order_id"), table_name="balance_transaction")
    op.drop_table("balance_transaction")
    op.drop_index(op.f("ix_platform_order_user_id"), table_name="platform_order")
    op.drop_table("platform_order")
    op.drop_index(op.f("ix_user_wallet_user_id"), table_name="user_wallet")
    op.drop_table("user_wallet")

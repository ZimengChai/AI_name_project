from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from . import Base


class UserWallet(Base):
    __tablename__ = "user_wallet"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id"), unique=True, nullable=False, index=True)
    balance_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    bonus_balance: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)


class PlatformOrder(Base):
    __tablename__ = "platform_order"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_no: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id"), nullable=False, index=True)
    order_type: Mapped[str] = mapped_column(String(20), nullable=False)
    plan_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    payment_channel: Mapped[str | None] = mapped_column(String(40), nullable=True)
    created_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    paid_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class BalanceTransaction(Base):
    __tablename__ = "balance_transaction"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id"), nullable=False, index=True)
    order_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("platform_order.id"), nullable=True, index=True)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    transaction_type: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)


class UserPlanEntitlement(Base):
    __tablename__ = "user_plan_entitlement"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id"), nullable=False, index=True)
    order_id: Mapped[int] = mapped_column(Integer, ForeignKey("platform_order.id"), nullable=False, index=True)
    plan_code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    remaining_name_calls: Mapped[int | None] = mapped_column(Integer, nullable=True)
    remaining_image_calls: Mapped[int | None] = mapped_column(Integer, nullable=True)
    unlimited: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    created_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)


class ApiUsageRecord(Base):
    __tablename__ = "api_usage_record"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id"), nullable=False, index=True)
    call_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    endpoint: Mapped[str] = mapped_column(String(100), nullable=False)
    billing_type: Mapped[str] = mapped_column(String(20), nullable=False)
    plan_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    entitlement_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("user_plan_entitlement.id"), nullable=True)
    request_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)

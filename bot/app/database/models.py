import enum
from typing import List, Optional
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine, AsyncSession
from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, Enum, Boolean, INTEGER
from datetime import datetime, timezone

engine = create_async_engine(url='sqlite+aiosqlite:///db.sqlite3')
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class VpnType(enum.Enum):
    VLESS = "vless"
    TROJAN = "trojan"
    VMESS = "vmess"
    WIREGUARD = "wireguard"
    OUTLINE = "outline"

class Base(AsyncAttrs, DeclarativeBase):
    pass

class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id = mapped_column(BigInteger, unique=True)
    username: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    referred_by: Mapped[Optional[int]] = mapped_column(ForeignKey('users.user_id'), nullable=True)
    balance: Mapped[int] = mapped_column(Integer, default=0)
    ref_balance: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    referrals: Mapped[List["User"]] = relationship(
        "User",
        back_populates="referrer",
        primaryjoin="User.user_id == foreign(User.referred_by)",
        lazy="selectin",
    )
    referrer: Mapped[Optional["User"]] = relationship(
        "User",
        back_populates="referrals",
        remote_side=[user_id]
    )
    vpn_keys: Mapped[List["VpnKey"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin"
    )
    pending_payments: Mapped[List["PendingPayment"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

class VpnKey(Base):
    __tablename__ = "vpn_keys"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    type: Mapped[VpnType] = mapped_column(Enum(VpnType))
    country: Mapped[str] = mapped_column(String)
    key: Mapped[str | None] = mapped_column(String, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    notified: Mapped[Boolean] = mapped_column(Boolean, default=False, nullable=False)
    months: Mapped[int] = mapped_column(INTEGER, nullable=False)

    user: Mapped["User"] = relationship(back_populates="vpn_keys")

class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    amount: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    user: Mapped["User"] = relationship(backref="payments")

class PendingPayment(Base):
    __tablename__ = "pending_payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    transaction_id: Mapped[str] = mapped_column(String, unique=True)
    amount: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    status: Mapped[str] = mapped_column(String, default="pending")  # pending, completed, expired

    user: Mapped["User"] = relationship(back_populates="pending_payments")

async def database_main():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
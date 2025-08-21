from datetime import datetime, timedelta, timezone, time
from zoneinfo import ZoneInfo
from app.database.models import Payment, User, VpnKey, VpnType, async_session, PendingPayment
from config import ADMIN_ID
from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import selectinload
from typing import List, Optional
from dateutil.relativedelta import relativedelta

def get_msk_midnight() -> datetime:
    msk_now = datetime.now(ZoneInfo("Europe/Moscow"))
    return datetime.combine(msk_now.date(), time.min, tzinfo=msk_now.tzinfo)

def get_utc_start_of_day() -> datetime:
    return get_msk_midnight().astimezone(ZoneInfo("UTC"))

async def set_user(user_id: int, username: str | None = None, referred_by: int | None = None) -> None:
    async with async_session() as session:
        user = await session.scalar(select(User).where(User.user_id == user_id))
        if user:
            return

        ref_user = None
        if referred_by and referred_by != user_id:
            ref_user = await session.scalar(select(User).where(User.user_id == referred_by))

        session.add(User(
            user_id=user_id,
            username=username,
            referred_by=ref_user.user_id if ref_user else None
        ))
        await session.commit()

async def get_user(user_id: int) -> Optional[User]:
    async with async_session() as session:
        user = await session.scalar(
            select(User)
            .options(selectinload(User.referrals))
            .where(User.user_id == user_id)
        )
        return user
    
async def get_all_users():
    async with async_session() as session:
        result = await session.execute(
            select(User)
            .options(selectinload(User.referrals))
        )
        return result.scalars().all()
    
async def add_vpn_key(user_id: int, vpn_type: VpnType, key: str | None, country: str, months: int = 1):
    async with async_session() as session:
        user = await session.scalar(select(User).where(User.user_id == user_id))
        if not user:
            return
        
        now = datetime.now(timezone.utc)
        expires_at = now + relativedelta(months=months)

        vpn_key = VpnKey(
            type=vpn_type,
            key=key,
            country=country,
            user_id=user_id,
            expires_at=expires_at,
            notified=False,
            months=months
        )

        session.add(vpn_key)
        await session.commit()
        return vpn_key.id

async def delete_vpn_key(key_id: int):
    async with async_session() as session:
        key = await session.get(VpnKey, key_id)
        if key:
            await session.delete(key)
            await session.commit()

async def update_vpn_key(key_id: int, new_key: str) -> bool:
    async with async_session() as session:
        vpn_key = await session.get(VpnKey, key_id)
        if not vpn_key:
            return False

        vpn_key.key = new_key
        await session.commit()
        return True
    
async def update_vpn_key_user_id(key_id: int, user_id: int) -> bool:
    async with async_session() as session:
        vpn_key = await session.get(VpnKey, key_id)
        if not vpn_key:
            return False

        vpn_key.user_id = user_id
        await session.commit()
        return True

async def update_vpn_key_expires_at(key_id: int, expires_at) -> bool:
    async with async_session() as session:
        vpn_key = await session.get(VpnKey, key_id)
        if not vpn_key:
            return False

        vpn_key.expires_at = expires_at
        await session.commit()
        return True

async def get_user_keys(user_id: int) -> List[VpnKey]:
    async with async_session() as session:
        user = await session.scalar(
            select(User).options(selectinload(User.vpn_keys)).where(User.user_id == user_id)
        )
        return user.vpn_keys if user else []
    
async def get_vpn_key_by_id(key_id: int) -> Optional[VpnKey]:
    async with async_session() as session:
        return await session.get(VpnKey, key_id)

async def get_vpn_key_by_params(vpn_type: VpnType, country: str, months: int) -> Optional[VpnKey]:
    async with async_session() as session:
        stmt = select(VpnKey).where(
            VpnKey.user_id == ADMIN_ID,
            VpnKey.type == vpn_type,
            VpnKey.country == country,
            VpnKey.months == months
            
        )
        result = await session.execute(stmt)
        return result.scalars().first()
    
async def get_vpn_keys_by_params(vpn_type: VpnType, country: str, months: int) -> Optional[VpnKey]:
    async with async_session() as session:
        stmt = select(VpnKey).where(
            VpnKey.user_id == ADMIN_ID,
            VpnKey.type == vpn_type,
            VpnKey.country == country,
            VpnKey.months == months
            
        )
        result = await session.execute(stmt)
        return result.scalars().all()
    
# now = datetime.now(timezone.utc)
# period_start = now + relativedelta(months=months - 1)
# period_end = now + relativedelta(months=months)
# VpnKey.expires_at >= period_start,
            # VpnKey.expires_at < period_end

async def change_user_balance(user_id: int, amount: int, set_value: bool = False) -> bool:
    async with async_session() as session:
        user = await session.scalar(
            select(User).where(User.user_id == user_id)
        )
        if not user:
            return False

        if set_value:
            user.balance = amount
        else:
            user.balance += amount
        await session.commit()
        return True

async def change_user_ref_balance(user_id: int, amount: int) -> bool:
    async with async_session() as session:
        user = await session.scalar(
            select(User).where(User.user_id == user_id)
        )
        if not user:
            return False

        user.ref_balance += amount
        await session.commit()
        return True

async def get_user_stats():
    async with async_session() as session:
        msk_tz = ZoneInfo("Europe/Moscow")
        now_msk = datetime.now(msk_tz)

        start_of_day_utc = get_utc_start_of_day()
        start_of_month_msk = now_msk.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        start_of_month_utc = start_of_month_msk.astimezone(ZoneInfo("UTC"))

        # Запросы
        users_today = await session.scalar(
            select(func.count()).where(User.created_at >= start_of_day_utc)
        )
        users_month = await session.scalar(
            select(func.count()).where(User.created_at >= start_of_month_utc)
        )
        users_total = await session.scalar(
            select(func.count()).select_from(User)
        )

        return {
            "today": users_today or 0,
            "month": users_month or 0,
            "total": users_total or 0
        }

async def get_payment_stats():
    async with async_session() as session:
        msk_tz = ZoneInfo("Europe/Moscow")
        now_msk = datetime.now(msk_tz)

        # Полночь по Москве → UTC
        start_of_day_utc = get_utc_start_of_day()

        # Начало недели по Москве (понедельник 00:00)
        start_of_week_msk = (now_msk - timedelta(days=now_msk.weekday()))
        start_of_week_msk = start_of_week_msk.replace(hour=0, minute=0, second=0, microsecond=0)
        start_of_week_utc = start_of_week_msk.astimezone(ZoneInfo("UTC"))

        # Начало месяца по Москве → UTC
        start_of_month_msk = now_msk.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        start_of_month_utc = start_of_month_msk.astimezone(ZoneInfo("UTC"))

        # Подсчёт выручки
        revenue_day = await session.scalar(
            select(func.sum(Payment.amount)).where(Payment.created_at >= start_of_day_utc)
        )
        revenue_week = await session.scalar(
            select(func.sum(Payment.amount)).where(Payment.created_at >= start_of_week_utc)
        )
        revenue_month = await session.scalar(
            select(func.sum(Payment.amount)).where(Payment.created_at >= start_of_month_utc)
        )
        revenue_total = await session.scalar(
            select(func.sum(Payment.amount))
        )

        # Количество платежей
        payments_day = await session.scalar(
            select(func.count()).where(Payment.created_at >= start_of_day_utc)
        )
        payments_month = await session.scalar(
            select(func.count()).where(Payment.created_at >= start_of_month_utc)
        )

        return {
            "revenue": {
                "day": revenue_day or 0,
                "week": revenue_week or 0,
                "month": revenue_month or 0,
                "total": revenue_total or 0,
            },
            "payments": {
                "day": payments_day or 0,
                "month": payments_month or 0
            }
        }

async def save_payment(user_id: int, amount: int):
    async with async_session() as session:
        payment = Payment(
            user_id=user_id,
            amount=amount,
            created_at=datetime.now(timezone.utc)
        )
        session.add(payment)
        await session.commit()

async def delete_expired_keys():
    async with async_session() as session:
        now = datetime.now(timezone.utc)
        await session.execute(
            delete(VpnKey).where(VpnKey.expires_at <= now)
        )
        await session.commit()

async def delete_vpn_key_by_id(key_id: int):
    async with async_session() as session:
        await session.execute(
            delete(VpnKey).where(VpnKey.id == key_id)
        )
        await session.commit()

def round_to_minute(dt: datetime) -> datetime:
    return dt.replace(second=0, microsecond=0)

async def get_expiring_soon_keys(hours_before=6) -> list[VpnKey]:
    now = datetime.now(timezone.utc)
    expires_before = now + timedelta(hours=hours_before)

    async with async_session() as session:
        stmt = select(VpnKey).where(
            VpnKey.expires_at > now,
            VpnKey.expires_at <= expires_before
        )
        result = await session.execute(stmt)
        return result.scalars().all()
    
async def update_notified(key_id: int, notified: bool):
    async with async_session() as session:
        vpn_key = await session.get(VpnKey, key_id)
        vpn_key.notified = notified
        await session.commit()

async def update_months_for_existing_keys():
    async with async_session() as session:
        result = await session.execute(select(VpnKey).where(VpnKey.months == None))
        keys = result.scalars().all()

        for key in keys:
            # допустим, ключ был выдан ровно на months от expires_at назад
            # если есть поле created_at — лучше использовать его!
            estimated_start = key.expires_at - relativedelta(months=1)
            for m in [1, 3, 6, 12]:
                if key.expires_at == (estimated_start + relativedelta(months=m)):
                    key.months = m
                    break
            else:
                # fallback: вычислим просто по дате
                diff = relativedelta(key.expires_at, estimated_start)
                key.months = diff.months or 1

        await session.commit()
        print(f"✅ Обновлено ключей: {len(keys)}")

async def patch_db_schema():
    async with async_session() as session:
        try:
            await session.execute(text("ALTER TABLE vpn_keys ADD COLUMN notified BOOLEAN NOT NULL DEFAULT 0"))
        except Exception as e:
            print("notified уже есть или ошибка:", e)

        try:
            await session.execute(text("ALTER TABLE vpn_keys ADD COLUMN months INTEGER"))
        except Exception as e:
            print("months уже есть или ошибка:", e)

        await session.commit()

async def save_pending_payment(user_id: int, transaction_id: str, amount: int) -> None:
    async with async_session() as session:
        payment = PendingPayment(
            user_id=user_id,
            transaction_id=transaction_id,
            amount=amount,
            created_at=datetime.now(timezone.utc),
            status="pending"
        )
        session.add(payment)
        await session.commit()

async def get_pending_payments() -> List[PendingPayment]:
    async with async_session() as session:
        result = await session.execute(
            select(PendingPayment).where(PendingPayment.status == "pending")
        )
        return result.scalars().all()

async def update_pending_payment_status(transaction_id: str, status: str) -> bool:
    async with async_session() as session:
        payment = await session.scalar(
            select(PendingPayment).where(PendingPayment.transaction_id == transaction_id)
        )
        if not payment:
            return False
        payment.status = status
        await session.commit()
        return True
import asyncio
import datetime
from datetime import timezone, timedelta
from aiogram import Bot
from zoneinfo import ZoneInfo

import app.database.requests as db
from payment import check_transaction_status
from config import ADMIN_ID

async def check_pending_payments(bot: Bot):
    while True:
        pending_payments = await db.get_pending_payments()
        current_time = datetime.datetime.now(timezone.utc)
        for payment in pending_payments:
            created_at_aware = payment.created_at.replace(tzinfo=ZoneInfo("UTC"))
            if current_time - created_at_aware > timedelta(hours=1):
                await db.update_pending_payment_status(payment.transaction_id, "expired")
                continue

            response = await check_transaction_status(payment.transaction_id)
            if response and response.status == 1: 
                user_id = payment.user_id
                amount = payment.amount

                await db.change_user_balance(user_id, amount)
                user = await db.get_user(user_id)
                await db.save_payment(user_id=user_id, amount=amount)

                if user.referred_by:
                    bonus = int(amount * 0.2)
                    await db.change_user_ref_balance(user.referred_by, bonus)
                    try:
                        await bot.send_message(
                            user.referred_by,
                            f"🎉 Ваш реферал пополнил баланс на {amount} ₽!\n"
                            f"💰 Вы получили {bonus} ₽ бонуса"
                        )
                    except Exception:
                        pass

                await bot.send_message(
                    user_id,
                    f'💸 Ваш баланс пополнен на {amount} ₽!\n\nСпасибо за оплату!'
                )

                await bot.send_message(
                    ADMIN_ID,
                    f'✅ Пополнение: +{amount} ₽\n'
                    '├ Метод: СБП\n'
                    f'└ Пользователь: `{user_id}`'
                )

                await db.update_pending_payment_status(payment.transaction_id, "completed")

        await asyncio.sleep(60)
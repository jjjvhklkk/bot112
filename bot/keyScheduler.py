from datetime import timedelta
from dateutil.relativedelta import relativedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from bot_instance import bot
from config import ADMIN_ID
import app.database.requests as db
import app.keyboards as kb

scheduler = AsyncIOScheduler()

pay_data = {
    "199": 1,
    "399": 3,
    "819": 6,
    "1339": 12
}
price_by_months = {months: int(price) for price, months in pay_data.items()}

@scheduler.scheduled_job("interval", minutes=1)
async def clear_expired():
    await db.delete_expired_keys()

    # Напоминание юзеру о продлении ключей
    expiring_keys = await db.get_expiring_soon_keys(hours_before=6)
    for key in expiring_keys:
        user = await db.get_user(key.user_id)

        # Автопродление
        months = key.months
        price = price_by_months.get(months)
        if user.balance >= price:
            # списываем оплату
            await db.change_user_balance(user.user_id, -int(price))
            # продлеваем срок действия
            key.expires_at += relativedelta(months=months)
            await db.update_vpn_key_expires_at(key.id, key.expires_at)
            expires_at = (key.expires_at + timedelta(hours=3)).strftime("%d.%m.%Y %H:%M")
            await bot.send_message(
                ADMIN_ID,
                f"✅ Продлён ключ для пользователя `{user.user_id}` на {months} мес!\n\n"
                f"Страна: {key.country}\n"
                f"Протокол: {kb.protocols.get(key.type.value)}\n"
                f"Срок действия до {expires_at} (МСК UTC+3)\n\n"
                f"`{key.key}`"
            )
            await bot.send_message(
                user.user_id,
                f"✅ Ключ `{key.key}` автоматически продлён на {months} мес!"
            )
            continue

        # Уведомление
        if not key.notified:
            await bot.send_message(
                chat_id=user.user_id,
                text=(
                    f"*⚠️ Внимание!*\n Срок действия вашего VPN-ключа "
                    f"по стране {key.country} ({kb.protocols.get(key.type.value)}) истекает через 6 часов!\n"
                    f"Ключ: `{key.key}`\n\n"
                    f"Пожалуйста, пополните баланс, чтобы продлить доступ заранее."
                )
            )
            await db.update_notified(key.id, True)

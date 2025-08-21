import asyncio
import logging

from aiogram import Dispatcher
from bot_instance import bot, cp

import app.database.requests as db
from app.handlers.main import router
from app.handlers.admin import admin_router
from app.database.models import database_main
from app.middlewares.admin import AdminOnlyMiddleware

from payment_check import check_pending_payments

from keyScheduler import scheduler


dp = Dispatcher()
dp.message.middleware(AdminOnlyMiddleware())
dp.callback_query.middleware(AdminOnlyMiddleware())


async def main():
    scheduler.start()

    await database_main()
    # await db.patch_db_schema()
    # await db.update_months_for_existing_keys()
    dp.include_router(router)
    dp.include_router(admin_router)
    await asyncio.gather(
        dp.start_polling(bot),
        cp.start_polling(),
        check_pending_payments(bot)
    )

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except (KeyboardInterrupt):
        print('Bot stopped')
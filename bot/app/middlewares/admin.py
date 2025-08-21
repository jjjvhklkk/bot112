from aiogram.types import Message, CallbackQuery
from aiogram.dispatcher.middlewares.base import BaseMiddleware
from aiogram.dispatcher.flags import get_flag
from typing import Callable, Dict, Any, Union
from config import ADMIN_ID


class AdminOnlyMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable,
        event: Union[Message, CallbackQuery],
        data: Dict[str, Any]
    ) -> Any:
        if not get_flag(data, "admin_only"):
            return await handler(event, data)

        user = getattr(event, "from_user", None)
        if not user or user.id != ADMIN_ID:
            return

        return await handler(event, data)

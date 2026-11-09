from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from aiosqlite import Connection

from app.database.user_account import get_user_data


class GetUserDataMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if not user:
            return await handler(event, data)

        db: Connection = data.get("db")
        user_data: dict = await get_user_data(db=db, tg_id=user.id)

        data["name"] = user_data["name"]
        data["is_anon"] = user_data["is_anon"]
        data["reg_date"] = user_data["reg_date"]

        return await handler(event, data)

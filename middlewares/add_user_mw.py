from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from aiosqlite import Connection

from database.user_account import add_user


class AddUserMiddleware(BaseMiddleware):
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

        await add_user(
            db=db,
            tg_id=user.id,
            first_name=user.first_name,
            username=user.username,
        )

        return await handler(event, data)

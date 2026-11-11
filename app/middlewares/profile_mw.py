import logging
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User
from aiosqlite import Connection

from app.database.exceptions import UserDataNotFound
from app.database.user_account import get_user_data

logger = logging.getLogger(__name__)


class GetUserDataMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        if not user:
            return await handler(event, data)

        db: Connection = data.get("db")

        try:
            user_data: dict[str, bool, str | None, str] = await get_user_data(
                db=db, tg_id=user.id
            )
        except UserDataNotFound:
            await event.answer(
                "Произошла какая-то ошибка. Не удалось получить данные о твоем аккаунте\n"
                "Связаться со мной @Xaash_dusty"
            )
            logger.error(
                "Не удалось получить информацию об аккаунте\n"
                f"Id: {user.id} | User: {user.username} | Name: {user.first_name}"
            )
            return
        else:
            data["name"] = user_data["name"]
            data["is_anon"] = bool(user_data["is_anon"])
            data["reg_date"] = user_data["reg_date"]

            last_change_time: str | None = user_data["last_change_time"]
            if last_change_time is None:
                data["remaining_time"] = None
            else:
                last_change_date = datetime.fromisoformat(last_change_time)

                # Прошедшее время
                elapsed_time: timedelta = datetime.now() - last_change_date
                # Оставшееся время
                remaining_time: timedelta = timedelta(days=1) - elapsed_time

                data["remaining_time"] = (
                    remaining_time if remaining_time > timedelta(0) else None
                )

        return await handler(event, data)

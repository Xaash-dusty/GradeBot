import logging
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta, timezone
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject, User
from aiosqlite import Connection, Row

from app.database.exceptions import UserDataNotFound
from app.database.users.accounts import get_user_data

logger = logging.getLogger(__name__)


class GetProfileDataMiddleware(BaseMiddleware):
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
            user_data: Row = await get_user_data(db=db, tg_id=user.id)
        except UserDataNotFound:
            text = (
                "Произошла какая-то ошибка. Не удалось получить данные о твоем аккаунте\n"
                "Связаться со мной @Xaash_dusty"
            )

            if isinstance(event, Message):
                await event.answer(text)
            elif isinstance(event, CallbackQuery):
                await event.answer(text, show_alert=True)

            logger.error(
                "Не удалось получить информацию об аккаунте\n"
                f"ID: {user.id} | User: {user.username} | Name: {user.first_name}"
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
                msk_tz = timezone(timedelta(hours=3))
                last_change_date = datetime.fromisoformat(last_change_time).replace(
                    tzinfo=msk_tz
                )

                # Прошедшее время
                elapsed_time: timedelta = datetime.now(tz=msk_tz) - last_change_date
                # Оставшееся время
                remaining_time: timedelta = timedelta(days=1) - elapsed_time

                data["remaining_time"] = (
                    remaining_time if remaining_time > timedelta(0) else None
                )

        return await handler(event, data)

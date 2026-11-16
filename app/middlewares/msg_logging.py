import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject, User

msg_logger = logging.getLogger("messages")


class MessageLoggingMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        if not user:
            return await handler(event, data)

        role: str = data["role"]

        if isinstance(event, Message):
            msg_logger.info(
                f"ID: {user.id} | User: @{user.username} | Name: {user.first_name} | Role: {role} |  Text: {event.text}"
            )
        elif isinstance(event, CallbackQuery):
            msg_logger.info(
                f"ID: {user.id} | User: @{user.username} | Name: {user.first_name} | Role: {role} |  Callback: {event.data}"
            )

        return await handler(event, data)

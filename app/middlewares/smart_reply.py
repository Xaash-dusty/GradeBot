from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from aiogram import BaseMiddleware
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardMarkup,
    Message,
    ReplyKeyboardMarkup,
    TelegramObject,
    User,
)


class ReplyFunc(Protocol):
    async def __call__(
        self,
        text: str,
        markup: InlineKeyboardMarkup | ReplyKeyboardMarkup | None = None,
        edit: bool = True,
        **kwargs: Any,
    ) -> Message | bool | None: ...


class SmartReplyMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        if not user:
            return await handler(event, data)

        async def reply(
            text: str,
            markup: InlineKeyboardMarkup | ReplyKeyboardMarkup | None = None,
            edit: bool = True,
            **kwargs,
        ) -> Message | bool | None:
            if isinstance(event, Message):
                return await event.answer(text, reply_markup=markup, **kwargs)

            if isinstance(event, CallbackQuery):
                await event.answer()
                if isinstance(event.message, Message):
                    if not edit:
                        return await event.message.answer(
                            text, reply_markup=markup, **kwargs
                        )
                    try:
                        return await event.message.edit_text(
                            text, reply_markup=markup, **kwargs
                        )
                    except TelegramBadRequest:
                        return await event.message.answer(
                            text, reply_markup=markup, **kwargs
                        )

        data["reply"] = reply
        return await handler(event, data)

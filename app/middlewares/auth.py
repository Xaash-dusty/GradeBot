import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, TelegramObject, User

from app.handlers.auth import AuthState

logger = logging.getLogger(__name__)


class AuthMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        if not user:
            return await handler(event, data)

        state: FSMContext = data.get("state")

        if not state:
            return await handler(event, data)

        has_acc: bool = data.get("has_acc")
        current_state = await state.get_state()

        if has_acc or current_state == AuthState.waiting_for_password.state:
            return await handler(event, data)

        await state.set_state(AuthState.waiting_for_password)
        await state.update_data(attempt=0)

        logger.info(
            f"Пользователь находится на этапе ввода пароля\nId: {user.id} User: {user.username} | Name: {user.first_name}"
        )

        if isinstance(event, Message):
            await event.answer(
                "У тебя нет аккаунта. Чтобы получить доступ к боту введи 8-значный пароль. У тебя есть 3 попытки\n"
                "Если у тебя нет пароля, обратись ко мне @Xaash_dusty\n\n"
                "Ожидаю пароль..."
            )
        elif isinstance(event, CallbackQuery):
            await event.answer(
                "Доступ ограничен. Введи пароль в чате. У тебя 3 попытки",
                show_alert=True,
            )

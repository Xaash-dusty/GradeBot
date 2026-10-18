import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, TelegramObject

from state_handlers.check_password import AuthStates

logger = logging.getLogger(__name__)


class AuthMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if not user:
            return await handler(event, data)

        state: FSMContext = data.get("state")
        status: str = data.get("status")

        if not state:
            return await handler(event, data)

        current_state = await state.get_state()

        if current_state == AuthStates.waiting_for_password.state:
            return await handler(event, data)

        if status == "None":
            await state.set_state(AuthStates.waiting_for_password)

            if isinstance(event, Message):
                await event.answer(
                    "У тебя нет аккаунта. Чтобы получить доступ к боту\n"
                    "Введи пароль...\n\n"
                    "Если у тебя нет пароля, обратись ко мне @Xaash_dusty"
                )
            elif isinstance(event, CallbackQuery):
                await event.answer(
                    "Доступ ограничен. Введи пароль в чате.", show_alert=True
                )

            return

        return await handler(event, data)

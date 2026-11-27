from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from aiogram import BaseMiddleware
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardMarkup,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    TelegramObject,
    User,
)

from app.states.subject import ClassSubjectState, PersonalSubjectState, SubjectInfoState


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

        state: FSMContext | None = data.get("state")

        async def _clear():
            if not state:
                return

            current_state: str = await state.get_state()

            if current_state not in (
                ClassSubjectState.waiting_for_subject.state,
                PersonalSubjectState.waiting_for_subject.state,
                SubjectInfoState.waiting_for_subject.state,
            ):
                await state.clear()
                return

            if isinstance(event, Message):
                await event.answer(
                    "Выбор предмета завершён", reply_markup=ReplyKeyboardRemove()
                )
            elif isinstance(event, CallbackQuery) and isinstance(
                event.message, Message
            ):
                await event.message.answer(
                    "Выбор предмета завершён", reply_markup=ReplyKeyboardRemove()
                )
            await state.clear()

        async def reply(
            text: str,
            markup: InlineKeyboardMarkup | ReplyKeyboardMarkup | None = None,
            do_edit: bool = True,
            **kwargs,
        ) -> Message | bool | None:
            if isinstance(event, Message):
                await _clear()
                return await event.answer(text, reply_markup=markup, **kwargs)

            if isinstance(event, CallbackQuery):
                await event.answer()
                if isinstance(event.message, Message):
                    if not do_edit:
                        await _clear()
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

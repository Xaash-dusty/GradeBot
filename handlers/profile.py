import logging
from datetime import timedelta

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection

from database.user_account import (
    anonymize_account,
    deanonymize_account,
    get_elapsed_time_anon_change,
)
from keyboards.common_menus import profile_kb
from middlewares.get_anonymity_mw import GetAnonymityMiddleware

logger = logging.getLogger(__name__)

router = Router()
router.message.middleware(GetAnonymityMiddleware())
router.callback_query.middleware(GetAnonymityMiddleware())


@router.message(Command("profile"))
@router.callback_query(F.data == "profile")
async def cmd_profile(event: Message | CallbackQuery, role: str, is_anon: bool):
    """Что писать в профиле?
    1 Пароль тебе вряд ли понадобится поэтому из соображений безопасности его тут нет. Не жди его здесь увидеть
    2 Дата регистрации аккаунта
    3 Статус активный | неактивный
    4

    Какие кнопки прикреплять?
    1 Изменить статус аккаунта (изменить сообщение и вывести сверху уведомление о смене статуса callback.answer("Статус изменен"))
    2 Оставить отзыв
    """
    text = f"<b>Профиль</b>\n\nАнонимность <i>{'Включена' if is_anon else 'Выключена'}</i>\nТвоя роль — <i>{role}</i>"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=profile_kb(is_anon=is_anon))
    else:
        await event.message.edit_text(text, reply_markup=profile_kb(is_anon=is_anon))
        await event.answer()


@router.message(Command("anon"))
@router.callback_query(F.data == "anonymize")
async def cb_anonymize(
    event: Message | CallbackQuery, db: Connection, role: str, is_anon: bool
):
    if is_anon:
        await event.answer("Невозможно включить анонимность, т.к. она уже включена")
        return

    elapsed_time: timedelta | None = await get_elapsed_time_anon_change(
        db=db, tg_id=event.from_user.id
    )
    if elapsed_time is not None and elapsed_time < timedelta(days=1):
        time_left: timedelta = timedelta(days=1) - elapsed_time
        seconds = int(time_left.total_seconds())
        hours, remainder = divmod(seconds, 3600)
        minutes, _ = divmod(remainder, 60)

        if isinstance(event, CallbackQuery):
            await event.answer(f"До смены анонимности {hours}ч {minutes}мин")
        else:
            await event.answer(
                "Ты не можешь менять анонимность, так как менял ее недавно\n"
                f"Возможность смены будет доступна через {hours}ч {minutes}мин"
            )
        return

    await anonymize_account(db=db, tg_id=event.from_user.id)
    if isinstance(event, CallbackQuery):
        await event.message.edit_text(
            f"<b>Профиль</b>\n\nАнонимность <i>Включена</i>\nТвоя роль — <i>{role}</i>",
            reply_markup=profile_kb(is_anon=True),
        )
    await event.answer("Анонимность включена")


@router.message(Command("deanon"))
@router.callback_query(F.data == "deanonymize")
async def cb_deanonymize(
    event: Message | CallbackQuery, db: Connection, role: str, is_anon: bool
):
    if not is_anon:
        await event.answer("Невозможно выключить анонимность, т.к. она уже выключена")
        return

    elapsed_time: timedelta | None = await get_elapsed_time_anon_change(
        db=db, tg_id=event.from_user.id
    )
    if elapsed_time is not None and elapsed_time < timedelta(days=1):
        time_left: timedelta = timedelta(days=1) - elapsed_time
        seconds = int(time_left.total_seconds())
        hours, remainder = divmod(seconds, 3600)
        minutes, _ = divmod(remainder, 60)

        if isinstance(event, CallbackQuery):
            await event.answer(f"До смены анонимности {hours}ч {minutes}мин")
        else:
            await event.answer(
                "Ты не можешь менять анонимность, так как менял ее недавно\n"
                f"Возможность смены будет доступна через {hours}ч {minutes}мин"
            )
        return

    await deanonymize_account(db=db, tg_id=event.from_user.id)
    if isinstance(event, CallbackQuery):
        await event.message.edit_text(
            f"<b>Профиль</b>\n\nАнонимность <i>Выключена</i>\nТвоя роль — <i>{role}</i>",
            reply_markup=profile_kb(is_anon=False),
        )
    await event.answer("Анонимность выключена")

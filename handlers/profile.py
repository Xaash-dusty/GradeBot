from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection

from database.dnevnik_account import (
    activate_dnevnik,
    anonymize_account,
    deactivate_dnevnik,
    deanonymize_account,
)
from keyboards.common_menus import profile_kb
from middlewares.get_anonymity_mw import GetAnonymityMiddleware

router = Router()
router.message.middleware(GetAnonymityMiddleware())
router.callback_query.middleware(GetAnonymityMiddleware())


@router.message(Command("profile"))
@router.callback_query(F.data == "profile")
async def cmd_profile(event: Message | CallbackQuery, status: str, is_anon: bool):
    """Что писать в профиле?
    1 Пароль тебе вряд ли понадобится поэтому из соображений безопасности его тут нет. Не жди его здесь увидеть
    2 Дата регистрации аккаунта
    3 Статус активный | неактивный
    4

    Какие кнопки прикреплять?
    1 Изменить статус аккаунта (изменить сообщение и вывести сверху уведомление о смене статуса callback.answer("Статус изменен"))
    2 Оставить отзыв
    """
    is_message = isinstance(event, Message)
    if is_message:
        await event.answer(
            f"Профиль\nСтатус: {status}\nАноним? {is_anon}",
            reply_markup=profile_kb(is_active=status == "active", is_anon=is_anon),
        )
    else:
        await event.message.edit_text(
            f"Профиль\nСтатус: {status}\nАноним? {is_anon}",
            reply_markup=profile_kb(is_active=status == "active", is_anon=is_anon),
        )
        await event.answer()


@router.callback_query(F.data.startswith("profile:"), F.data.endswith("activate"))
async def cb_change_status(
    callback: CallbackQuery, db: Connection, status: str, is_anon: bool
):
    action = callback.data.split(":")[1]
    if (
        status == "active"
        and action == "activate"
        or status == "inactive"
        and action == "deactivate"
    ):
        await callback.answer("Невозможно изменить статус")
        return
    if action == "activate":
        await activate_dnevnik(db=db, tg_id=callback.from_user.id)
        await callback.message.edit_text(
            f"Профиль\nСтатус: {status}\nАноним? {is_anon}",
            reply_markup=profile_kb(is_active=True, is_anon=is_anon),
        )
        await callback.answer("Аккаунт активирован")
    else:
        await deactivate_dnevnik(db=db, tg_id=callback.from_user.id)
        await callback.message.edit_text(
            f"Профиль\nСтатус: {status}\nАноним? {is_anon}",
            reply_markup=profile_kb(is_active=False, is_anon=is_anon),
        )
        await callback.answer("Аккаунт деактивирован")


@router.callback_query(F.data.startswith("profile:"), F.data.endswith("anonymize"))
async def cb_change_anonymity(
    callback: CallbackQuery, db: Connection, status: str, is_anon: bool
):
    action = callback.data.split(":")[1]
    if is_anon and action == "anonymize" or not is_anon and action == "deanonymize":
        await callback.answer("Невозможно изменить анонимность")
        return
    if action == "anonymize":
        await anonymize_account(db=db, tg_id=callback.from_user.id)
        await callback.message.edit_text(
            f"Профиль\nСтатус: {status}\nАноним? True",
            reply_markup=profile_kb(is_active=status == "active", is_anon=True),
        )
        await callback.answer("Анонимность включена")
    else:
        await deanonymize_account(db=db, tg_id=callback.from_user.id)
        await callback.message.edit_text(
            f"Профиль\nСтатус: {status}\nАноним? False",
            reply_markup=profile_kb(is_active=status == "active", is_anon=False),
        )
        await callback.answer("Анонимность отключена")

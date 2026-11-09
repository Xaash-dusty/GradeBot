import logging
from datetime import timedelta

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection

from app.database.user_account import (
    anonymize_account,
    deanonymize_account,
    get_elapsed_time_anon_change,
)
from app.keyboards.common_kbs import profile_kb
from app.middlewares.profile_mw import GetUserDataMiddleware
from app.text_interface import get_profile_text

logger = logging.getLogger(__name__)

router = Router()
router.message.middleware(GetUserDataMiddleware())
router.callback_query.middleware(GetUserDataMiddleware())


@router.message(Command("profile"))
@router.callback_query(F.data == "profile")
async def cmd_profile(
    event: Message | CallbackQuery,
    name: str,
    role: str,
    is_anon: bool,
    reg_date: str,
    db: Connection,
):
    elapsed_time: timedelta | None = await get_elapsed_time_anon_change(
        db=db, tg_id=event.from_user.id
    )
    text = get_profile_text(elapsed_time, is_anon, name, reg_date, role)
    if isinstance(event, Message):
        await event.answer(text, reply_markup=profile_kb(is_anon=is_anon))
    else:
        await event.message.edit_text(text, reply_markup=profile_kb(is_anon=is_anon))
        await event.answer()


@router.message(Command("anon"))
@router.callback_query(F.data == "anonymize")
async def cb_anonymize(
    event: Message | CallbackQuery,
    db: Connection,
    name: str,
    role: str,
    is_anon: bool,
    reg_date: str,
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
            get_profile_text(timedelta(days=1), is_anon, name, reg_date, role),
            reply_markup=profile_kb(is_anon=True),
        )
    await event.answer("Анонимность включена")


@router.message(Command("deanon"))
@router.callback_query(F.data == "deanonymize")
async def cb_deanonymize(
    event: Message | CallbackQuery,
    db: Connection,
    name: str,
    role: str,
    is_anon: bool,
    reg_date: str,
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
            get_profile_text(timedelta(days=1), is_anon, name, reg_date, role),
            reply_markup=profile_kb(is_anon=False),
        )
    await event.answer("Анонимность выключена")

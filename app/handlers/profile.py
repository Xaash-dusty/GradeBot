import logging
from datetime import timedelta

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection

from app.database.user_account import anonymize_account, deanonymize_account
from app.keyboards.common_kbs import confirm_kb, profile_kb
from app.middlewares.profile_mw import GetUserDataMiddleware
from app.text_interface import format_timedelta, get_profile_text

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
    remaining_time: timedelta | None,
):
    text: str = get_profile_text(remaining_time, is_anon, name, reg_date, role)
    if isinstance(event, Message):
        await event.answer(text, reply_markup=profile_kb(is_anon=is_anon))
    else:
        await event.message.edit_text(text, reply_markup=profile_kb(is_anon=is_anon))
        await event.answer()


@router.message(Command("anon"))
@router.callback_query(F.data == "anonymize")
async def cb_anonymize_confirm(
    event: Message | CallbackQuery, is_anon: bool, remaining_time: timedelta | None
):
    if is_anon:
        await event.answer(
            "Невозможно включить анонимность, т.к. она уже включена\nЧтобы выключить /deanon"
        )
        return

    remaining_time_str: str | None = format_timedelta(remaining_time)
    if remaining_time_str:
        if isinstance(event, CallbackQuery):
            await event.answer(f"До смены анонимности {remaining_time_str}")
        else:
            await event.answer(
                "Ты не можешь менять анонимность, так как менял ее недавно\n"
                f"Возможность смены будет доступна через {remaining_time_str}"
            )
        return

    if isinstance(event, Message):
        await event.answer(
            "Ты уверен что хочешь включить анонимность? Другие пользователи не смогут увидеть твое имя",
            reply_markup=confirm_kb(
                on_yes="anonymize:confirm", on_no="anonymize:cancel"
            ),
        )
    else:
        await event.answer()
        await event.message.answer(
            "Ты уверен что хочешь включить анонимность? Другие пользователи не смогут увидеть твое имя",
            reply_markup=confirm_kb(
                on_yes="anonymize:confirm", on_no="anonymize:cancel"
            ),
        )


@router.callback_query(F.data.startswith("anonymize:"))
async def cb_anonymize(
    callback: CallbackQuery,
    is_anon: bool,
    remaining_time: timedelta | None,
    db: Connection,
):
    agreement = callback.data.split(":")[1]
    if agreement == "confirm":
        if is_anon:
            await callback.answer(
                "Невозможно включить анонимность, т.к. она уже включена\nЧтобы выключить /deanon"
            )
            return

        remaining_time_str: str | None = format_timedelta(remaining_time)
        if remaining_time_str:
            await callback.answer(f"До смены анонимности: {remaining_time_str}")
            return

        await anonymize_account(db=db, tg_id=callback.from_user.id)
        await callback.answer("Анонимность успешно включена", show_alert=True)
        await callback.message.delete()
    else:
        await callback.answer()
        await callback.message.delete()


@router.message(Command("deanon"))
@router.callback_query(F.data == "deanonymize")
async def cb_deanonymize_confirm(
    event: Message | CallbackQuery,
    remaining_time: timedelta | None,
    is_anon: bool,
):
    if not is_anon:
        await event.answer(
            "Невозможно выключить анонимность, т.к. она уже выключена\nЧтобы включить /anon"
        )
        return

    remaining_time_str: str | None = format_timedelta(remaining_time)
    if remaining_time_str:
        if isinstance(event, CallbackQuery):
            await event.answer(f"До смены анонимности {remaining_time_str}")
        else:
            await event.answer(
                "Ты не можешь менять анонимность, так как менял ее недавно\n"
                f"Возможность смены будет доступна через {remaining_time_str}"
            )
        return

    if isinstance(event, Message):
        await event.answer(
            "Ты уверен что хочешь выключить анонимность? Другие пользователи смогут увидеть твое имя",
            reply_markup=confirm_kb(
                on_yes="deanonymize:confirm", on_no="deanonymize:cancel"
            ),
        )
    else:
        await event.answer()
        await event.message.answer(
            "Ты уверен что хочешь выключить анонимность? Другие пользователи смогут увидеть твое имя",
            reply_markup=confirm_kb(
                on_yes="deanonymize:confirm", on_no="deanonymize:cancel"
            ),
        )


@router.callback_query(F.data.startswith("deanonymize:"))
async def cb_deanonymize(
    callback: CallbackQuery,
    is_anon: bool,
    remaining_time: timedelta | None,
    db: Connection,
):
    agreement = callback.data.split(":")[1]
    if agreement == "cancel":
        await callback.answer()
        await callback.message.delete()
        return

    if not is_anon:
        await callback.answer(
            "Невозможно выключить анонимность, т.к. она уже выключена\nЧтобы включить ее /anon"
        )
        return

    remaining_time_str: str | None = format_timedelta(remaining_time)
    if remaining_time_str:
        await callback.answer(f"До смены анонимности: {remaining_time_str}")
        return

    await deanonymize_account(db=db, tg_id=callback.from_user.id)
    await callback.answer("Анонимность успешно выключена", show_alert=True)
    await callback.message.delete()

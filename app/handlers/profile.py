from datetime import timedelta

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection

from app.database.users.accounts import anonymize_account, deanonymize_account
from app.keyboards.general import confirm_kb, profile_kb
from app.middlewares.profile import GetProfileDataMiddleware
from app.middlewares.smart_reply import ReplyFunc
from app.texts.profile import get_profile_text
from app.utils.formatters import format_timedelta

router = Router()
router.message.middleware(GetProfileDataMiddleware())
router.callback_query.middleware(GetProfileDataMiddleware())


@router.message(Command("profile"))
@router.callback_query(F.data == "profile")
async def cmd_profile(
    event: Message | CallbackQuery,
    reply: ReplyFunc,
    name: str,
    role: str,
    is_anon: bool,
    reg_date: str,
    remaining_time: timedelta | None,
):
    text: str = get_profile_text(remaining_time, is_anon, name, reg_date, role)
    await reply(text=text, markup=profile_kb(is_anon))


@router.message(Command("anon", "deanon"), StateFilter(None))
@router.callback_query(F.data.in_({"anonymize", "deanonymize"}), StateFilter(None))
async def cb_anon_toggle_confirm(
    event: Message | CallbackQuery,
    reply: ReplyFunc,
    is_anon: bool,
    remaining_time: timedelta | None,
):
    want_anon = (
        event.text == "/anon"
        if isinstance(event, Message)
        else event.data == "anonymize"
    )

    if want_anon == is_anon:
        status = "включена" if is_anon else "выключена"
        cmd = "/deanon" if is_anon else "/anon"
        action = "выключить" if is_anon else "включить"
        await event.answer(
            f"Невозможно {action} анонимность, т.к. она уже {status}\nЧтобы {action} {cmd}"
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

    if want_anon:
        text = "Ты уверен, что хочешь включить анонимность? Другие пользователи не смогут увидеть твое имя"
        markup = confirm_kb(on_yes="anonymize:confirm", on_no="anonymize:cancel")
    else:
        text = "Ты уверен, что хочешь выключить анонимность? Другие пользователи смогут увидеть твое имя"
        markup = confirm_kb(on_yes="deanonymize:confirm", on_no="deanonymize:cancel")

    await reply(text=text, markup=markup)


@router.callback_query(
    F.data.startswith(("anonymize:", "deanonymize:")), StateFilter(None)
)
async def cb_anon_toggle_apply(
    callback: CallbackQuery,
    name: str,
    role: str,
    is_anon: bool,
    remaining_time: timedelta | None,
    reg_date: str,
    db: Connection,
):
    action, agreement = callback.data.split(":", 1)
    want_anon = action == "anonymize"

    if agreement == "cancel":
        text: str = get_profile_text(remaining_time, is_anon, name, reg_date, role)
        await callback.answer()
        await callback.message.edit_text(text, reply_markup=profile_kb(is_anon))
        return

    if want_anon == is_anon:
        status = "включена" if is_anon else "выключена"
        await callback.answer(f"Анонимность уже {status}")
        return

    remaining_time_str: str | None = format_timedelta(remaining_time)
    if remaining_time_str:
        await callback.answer(
            f"До смены анонимности: {remaining_time_str}", show_alert=True
        )
        return

    if want_anon:
        await anonymize_account(db=db, tg_id=callback.from_user.id)
        alert_text = "Анонимность успешно включена"
    else:
        await deanonymize_account(db=db, tg_id=callback.from_user.id)
        alert_text = "Анонимность успешно выключена"

    text: str = get_profile_text(timedelta(days=1), want_anon, name, reg_date, role)
    await callback.answer(alert_text, show_alert=True)
    await callback.message.edit_text(text, reply_markup=profile_kb(is_anon=want_anon))

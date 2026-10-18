from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection

from database.dnevnik_account import activate_dnevnik, deactivate_dnevnik
from keyboards.common_menus import start_menu

router = Router()


@router.message(Command("activate"))
@router.callback_query(F.data == "activation")
async def cmd_activate_dnevnik(
    event: Message | CallbackQuery, db: Connection, status: str
):
    is_message = isinstance(event, Message)
    if status == "active":
        await event.answer("У тебя уже активирован аккаунт")
        return

    await activate_dnevnik(db=db, tg_id=event.from_user.id)
    text = "Аккаунт успешно активирован вновь. Теперь ты можешь увидеть свои оценки или сравнить их с оценками других"
    if is_message:
        await event.answer(text, reply_markup=start_menu())
    else:
        await event.message.edit_text(text, reply_markup=start_menu())
        await event.answer()


@router.message(Command("deactivate"))
async def cmd_deactivate_dnevnik(message: Message, db: Connection, status: str):
    if status == "inactive":
        await message.answer("У тебя уже деактивирован аккаунт")
        return

    await deactivate_dnevnik(db=db, tg_id=message.from_user.id)
    await message.answer(
        "Аккаунт успешно деактивирован. Чтобы снова смотреть свои оценки, просто напиши /activate"
    )

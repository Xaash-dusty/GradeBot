import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from app.callbacks.marks import PersonalMarksView
from app.database.school.marks import get_class_final, get_user_final
from app.keyboards.marks import class_final_kb, personal_final_kb
from app.middlewares.smart_reply import ReplyFunc
from app.texts.marks.final import (
    get_class_final_text,
    get_personal_final_table,
    get_personal_final_text,
)

router = Router()
logger = logging.getLogger(__name__)


@router.message(Command("my_final"))
@router.callback_query(PersonalMarksView.filter(F.is_final))
async def cmd_personal_final(
    event: Message | CallbackQuery,
    reply: ReplyFunc,
    db: Connection,
    callback_data: PersonalMarksView | None = None,
):
    rows: list[Row] = await get_user_final(db=db, tg_id=event.from_user.id)

    if not rows:
        await event.answer("По какой-то причине четвертные оценки не найдены")
        logger.warning(
            "Пользователь не смог получить свои четвертные оценки\n"
            f"ID: {event.from_user.id} | User: {event.from_user.username} | Name: {event.from_user.first_name}"
        )
        return

    is_table: bool = callback_data.is_table if callback_data else False

    if not is_table:
        text: str = get_personal_final_text(rows)
    else:
        text: str = get_personal_final_table(rows)

    await reply(text=text, markup=personal_final_kb(is_table=not is_table))


@router.message(Command("class_final"))
@router.callback_query(F.data == "class_final")
async def cmd_class_final(
    event: Message | CallbackQuery, reply: ReplyFunc, db: Connection
):
    rows: list[Row] = await get_class_final(db=db, tg_id=event.from_user.id)

    if not rows:
        await event.answer("Оценки класса пока не найдены")
        logger.warning(
            "Пользователь не смог получить оценки класса\n"
            f"ID: {event.from_user.id} | User: {event.from_user.username} | Name: {event.from_user.first_name}"
        )
        return

    text: str = get_class_final_text(rows)

    await reply(text=text, markup=class_final_kb())

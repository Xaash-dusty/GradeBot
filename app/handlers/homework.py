from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from app.database.school.works import get_homeworks
from app.keyboards.works import homework_kb
from app.middlewares.smart_reply import ReplyFunc
from app.texts.works import get_homework_text

router = Router()


@router.message(Command("homework"))
@router.callback_query(F.data == "homework")
async def cmd_homeworks(
    event: Message | CallbackQuery, db: Connection, reply: ReplyFunc
):
    rows: list[Row] = await get_homeworks(db=db, tg_id=event.from_user.id)
    if not rows:
        if isinstance(event, Message):
            await event.answer("Не удалось найти домашнее задание")
        else:
            await event.answer("Не удалось найти домашнее задание", show_alert=True)
        return

    text: str = get_homework_text(rows)

    await reply(text, markup=homework_kb())

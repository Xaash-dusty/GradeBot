import html
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from app.database.school.works import get_homeworks
from app.keyboards.works import homework_kb
from app.middlewares.smart_reply import ReplyFunc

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

    blocks: list[str] = ["<b>Домашнее задание</b>"]
    for r in rows:
        subject: str = html.escape(r["subject"])
        hw: str = html.escape(r["homework"])
        date: str = datetime.fromisoformat(r["date"]).strftime("%d.%m")

        if hw.strip().lower() not in ("", ".", "не задано", "не написано"):
            blocks.append(f"<b>{subject}</b> — <i>{date}</i>\n📃 {hw}")

    await reply("\n\n".join(blocks), markup=homework_kb())

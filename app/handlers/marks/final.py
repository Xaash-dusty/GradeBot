import html
import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from app.callbacks.marks import PersonalMarksView
from app.database.school.marks import get_class_final, get_user_final
from app.keyboards.marks import class_final_kb, personal_final_kb
from app.middlewares.smart_reply import ReplyFunc
from app.texts.personal_marks import get_personal_final_info, get_personal_final_table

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
        text: str = get_personal_final_info(rows)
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

    blocks: list[str] = ["<b>📊 Твоя успеваемость на фоне класса</b>"]

    for r in rows:
        subject: str = html.escape(str(r["subject"]))
        class_avg: float | None = r["class_avg"]
        my_avg: float | None = r["my_avg"]

        if class_avg is None:
            details = "⏳ Пока нет оценок"
        elif my_avg is None:
            details = f"👥 Средний балл класса: <b>{float(class_avg):.2f}</b>\nУ тебя пока нет оценок"
        else:
            class_score = round(float(class_avg), 2)
            my_score = round(float(my_avg), 2)
            diff: float = round(my_score - class_score, 2)

            if diff > 0:
                emoji = "💎" if diff > 0.65 else "🟢"
                result = f"{emoji} Выше среднего на <b>+{diff}</b>"
            elif diff < 0:
                emoji = "🔴" if diff < -0.65 else "🟡"
                result = f"{emoji} Ниже среднего на <b>{diff}</b>"
            else:
                result = "⚪️ На уровне среднего балла класса"

            details = (
                f"👥 Класс: <b>{class_score}</b> • 👤 Ты: <b>{my_score}</b>\n{result}"
            )

        blocks.append(f"<b>{subject}</b>\n{details}")

    blocks.append(
        "ℹ️ <i>Средний балл класса рассчитан по всем оценкам с учётом веса работ, "
        "в том числе учеников, которые не подключили аккаунт к боту.</i>"
    )

    await reply(text="\n\n".join(blocks), markup=class_final_kb())

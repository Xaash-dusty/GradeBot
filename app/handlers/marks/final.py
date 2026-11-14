import logging
import math

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from app.database.school.marks import get_class_final, get_user_final
from app.keyboards.marks import class_final_kb, personal_final_kb
from app.texts.marks import get_count_marks, get_total_marks

router = Router()
logger = logging.getLogger(__name__)


@router.message(Command("my_final"))
@router.callback_query(F.data == "personal_final")
async def cmd_personal_final(event: Message | CallbackQuery, db: Connection):
    rows: list[Row] = await get_user_final(db=db, tg_id=event.from_user.id)

    if not rows:
        await event.answer("По какой-то причине четвертные оценки не найдены")
        logger.warning(
            "Пользователь не смог получить свои четвертные оценки\n"
            f"ID: {event.from_user.id} | User: {event.from_user.username} | Name: {event.from_user.first_name}"
        )
        return

    blocks: list[str] = ["<b>Твои четвертные оценки</b>"]
    totals: list[int | None] = [
        math.floor(float(r["wa_score"]) + 0.5) if r["wa_score"] is not None else None
        for r in rows
    ]
    clean_totals: list[int] = list(filter(lambda x: x is not None, totals))

    total_marks = f"<pre>{'\n'.join(get_total_marks(rows, totals))}</pre>"
    blocks.append(total_marks)

    if clean_totals:
        absolute_score = f"Итоговый средний балл <b>{sum(clean_totals) / len(clean_totals):.2f}</b>"
        blocks.append(absolute_score)

    count_marks = f"{'\n'.join(get_count_marks(clean_totals))}"
    blocks.append(f"Кол-во оценок:\n{count_marks}")
    if isinstance(event, Message):
        await event.answer("\n\n".join(blocks), reply_markup=personal_final_kb())
    else:
        await event.answer()
        await event.message.edit_text(
            "\n\n".join(blocks), reply_markup=personal_final_kb()
        )


@router.message(Command("class_final"))
@router.callback_query(F.data == "class_final")
async def cmd_class_final(event: Message | CallbackQuery, db: Connection):
    rows: list[Row] = await get_class_final(db=db, tg_id=event.from_user.id)

    if not rows:
        await event.answer("По какой-то причине четвертные оценки класса не найдены")
        logger.warning(
            "Пользователь не смог получить четвертные оценки класса\n"
            f"ID: {event.from_user.id} | User: {event.from_user.username} | Name: {event.from_user.first_name}"
        )
        return

    subject_len: int = max(len(row["subject"]) for row in rows)
    lines: list[str] = [
        f"{'Предмет':<{subject_len}} | {'Ср в классе':<12} | {'Мой':<4} | Разница"
    ]
    for r in rows:
        sub_str = f"{r['subject']:<{subject_len}}"

        if r["class_avg"] is None:
            lines.append(f"{sub_str} | {'Нет оценок':<12} | {'—':<4} | —")
        elif r["my_avg"] is None:
            lines.append(f"{sub_str} | {r['class_avg']:<12.2f} | {'—':<4} | —")
        else:
            diff: float = r["my_avg"] - r["class_avg"]
            lines.append(
                f"{sub_str} | {r['class_avg']:<12.2f} | {r['my_avg']:<4.2f} | {diff:+.2f}"
            )

    text = f"<b>{'Четвертные оценки класса'}</b>\n\n<pre>{'\n'.join(lines)}</pre>"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=class_final_kb())
    else:
        await event.answer()
        await event.message.edit_text(text, reply_markup=class_final_kb())

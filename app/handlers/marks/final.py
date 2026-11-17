import logging
import math

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from app.database.school.marks import get_class_final, get_user_final
from app.keyboards.marks import class_final_kb, personal_final_kb
from app.middlewares.smart_reply import ReplyFunc
from app.texts.marks import get_personal_final_info

router = Router()
logger = logging.getLogger(__name__)


@router.message(Command("my_final"))
@router.callback_query(F.data == "personal_final")
async def cmd_personal_final(
    event: Message | CallbackQuery, reply: ReplyFunc, db: Connection
):
    rows: list[Row] = await get_user_final(db=db, tg_id=event.from_user.id)

    if not rows:
        await event.answer("По какой-то причине четвертные оценки не найдены")
        logger.warning(
            "Пользователь не смог получить свои четвертные оценки\n"
            f"ID: {event.from_user.id} | User: {event.from_user.username} | Name: {event.from_user.first_name}"
        )
        return

    await reply(
        text=get_personal_final_info(rows), markup=personal_final_kb(is_table=False)
    )


@router.callback_query(F.data == "personal_final_table")
async def cb_personal_final_table(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_user_final(db=db, tg_id=callback.from_user.id)

    if not rows:
        await callback.answer("По какой-то причине четвертные оценки не найдены")
        logger.warning(
            "Пользователь не смог получить свои четвертные оценки\n"
            f"ID: {callback.from_user.id} | User: {callback.from_user.username} | Name: {callback.from_user.first_name}"
        )
        return

    subject_len: int = max(*(len(r["subject"].split(" ")[0]) for r in rows), 7)

    lines: list[str] = [f" № | {'Предмет':<{subject_len}} |  Ср  | Ср.взвеш | Итог"]

    for n, r in enumerate(rows, start=1):
        subject: str = r["subject"].split()[0]
        avg = float(r["avg_score"] or 0)

        if avg == 0:
            tail: str = f"{'—':<4} | {'—':<8} | —"
        else:
            wa = float(r["wa_score"])
            total: int = math.floor(wa + 0.5)

            tail: str = f"{avg:.2f} | {wa:<8.2f} | {total}"

        lines.append(f"{n:2} | {subject:<{subject_len}} | {tail}")

    await callback.answer()
    await callback.message.edit_text(
        f"🎓 <b>Итоговые оценки (таблица)</b>\n\n<pre>{'\n'.join(lines)}</pre>",
        reply_markup=personal_final_kb(is_table=True),
    )


@router.message(Command("class_final"))
@router.callback_query(F.data == "class_final")
async def cmd_class_final(
    event: Message | CallbackQuery, reply: ReplyFunc, db: Connection
):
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
        f"{'Предмет':<{subject_len}} | {'Ср в классе':<12} | {'Твой':<4} | Разница"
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

    await reply(
        text=f"<b>{'Четвертные оценки класса'}</b>\n\n<pre>{'\n'.join(lines)}</pre>",
        markup=class_final_kb(),
    )

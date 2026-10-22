import logging
import math
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from database.get_school_data import (
    get_user_controls,
    get_user_final,
    get_user_marks,
    get_user_period_works,
)
from keyboards.common_menus import back_kb
from keyboards.personal_marks_kbs import (
    personal_controls_kb,
    personal_final_kb,
    personal_marks_kb,
    personal_marks_table_kb,
    personal_menu,
    personal_works_kb,
)

router = Router()
logger = logging.getLogger(__name__)


@router.message(Command("me"))
@router.callback_query(F.data == "personal_menu")
async def cmd_personal_menu(event: Message | CallbackQuery):
    text = "<b>Мои оценки</b>\n\nВыбери, что ты хочешь узнать"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=personal_menu())
    else:
        await event.message.edit_text(text, reply_markup=personal_menu())
        await event.answer()


@router.message(Command("marks"))
@router.callback_query(F.data == "personal_marks")
async def cmd_personal_marks(event: Message | CallbackQuery, db: Connection):
    rows: list[Row] = await get_user_marks(db=db, tg_id=event.from_user.id)

    if not rows:
        await event.answer("По какой-то причине оценки не найдены")
        logger.warning(
            "Пользователь не смог получить свои оценки\n"
            f"Id: {event.from_user.id} | User: {event.from_user.username} | Name: {event.from_user.first_name}"
        )
        return

    blocks: list[str] = ["<b>Мои оценки</b>"]
    for r in rows:
        total = math.floor(float(r["wa_score"]) + 0.5)
        blocks.append(
            f"<b>{r['subject']} — {r['wa_score']:.2f} (ср.взвеш) — {total}</b>\n<i>Оценки: {r['marks']}</i>"
        )

    if isinstance(event, Message):
        await event.answer("\n\n".join(blocks), reply_markup=personal_marks_kb())
    else:
        await event.message.edit_text(
            "\n\n".join(blocks), reply_markup=personal_marks_kb()
        )
        await event.answer()


@router.message(Command("marks_table"))
@router.callback_query(F.data == "personal_marks_table")
async def cmd_personal_marks_table(event: Message | CallbackQuery, db: Connection):
    rows: list[Row] = await get_user_marks(db=db, tg_id=event.from_user.id)

    if not rows:
        await event.answer("По какой-то причине оценки не найдены")
        logger.warning(
            "Пользователь не смог получить свои оценки\n"
            f"Id: {event.from_user.id} | User: {event.from_user.username} | Name: {event.from_user.first_name}"
        )
        return

    max_subject_len: int = max(len(row["subject"]) for row in rows)
    lines: list[str] = [f"{'Предмет':<{max_subject_len}} | {'Оценки':<25} | Ср.вз"]

    for r in rows:
        lines.append(
            f"{r['subject']:<{max_subject_len}} | {r['marks']:<25} | {r['wa_score']:.2f}"
        )

    text = f"<b>Мои оценки</b>\n\n<pre>{'\n'.join(lines)}</pre>"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=personal_marks_table_kb())
    else:
        await event.message.edit_text(text, reply_markup=personal_marks_table_kb())
        await event.answer()


def get_total_marks(rows: list[Row], totals: list[int]) -> list[str]:
    max_subject_len: int = max(len(row["subject"]) for row in rows)
    lines: list[str] = [
        f"{'Предмет':<{max_subject_len}} | {'Средний взвешенный':<18} | Итог"
    ]
    for r, total in zip(rows, totals):
        lines.append(
            f"{r['subject']:<{max_subject_len}} | {r['wa_score']:<18.2f} | {total}"
        )
    return lines


def get_count_marks(marks: list[int]) -> list[str]:
    fives, fours, threes, twos, ones = (
        marks.count(5),
        marks.count(4),
        marks.count(3),
        marks.count(2),
        marks.count(1),
    )
    result: list[str] = []
    if fives:
        result.append(f"Пятерок {fives}")
    if fours:
        result.append(f"Четверок {fours}")
    if threes:
        result.append(f"Троек {threes}")
    if twos:
        result.append(f"Двоек {twos}")
    if ones:
        result.append(f"Единиц {ones}")
    return result


@router.message(Command("final"))
@router.callback_query(F.data == "personal_final")
async def cmd_personal_final(event: Message | CallbackQuery, db: Connection):
    rows: list[Row] = await get_user_final(db=db, tg_id=event.from_user.id)

    if not rows:
        await event.answer("По какой-то причине четвертные оценки не найдены")
        logger.warning(
            "Пользователь не смог получить свои четвертные оценки\n"
            f"Id: {event.from_user.id} | User: {event.from_user.username} | Name: {event.from_user.first_name}"
        )
        return

    results: list[str] = ["<b>Четвертные оценки</b>\n"]
    totals: list[int] = [math.floor(float(r["wa_score"]) + 0.5) for r in rows]

    total_marks = f"<pre>{'\n'.join(get_total_marks(rows, totals))}</pre>"
    results.append(total_marks)

    absolute_score = f"Общий средний балл {sum(totals) / len(totals)}"
    results.append(absolute_score)

    count_marks = f"{'\n'.join(get_count_marks(totals))}"
    results.append(count_marks)
    if isinstance(event, Message):
        await event.answer("\n".join(results), reply_markup=personal_final_kb())
    else:
        await event.message.edit_text(
            "\n".join(results), reply_markup=personal_final_kb()
        )
        await event.answer()


@router.message(Command("works"))
@router.callback_query(F.data == "personal_works")
async def cmd_personal_works_menu(event: Message | CallbackQuery):
    text = "<b>Мои последние работы</b>\n\nВыбери, что ты хочешь узнать"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=personal_works_kb())
    else:
        await event.message.edit_text(text, reply_markup=personal_works_kb())
        await event.answer()


@router.message(Command("today"))
@router.callback_query(F.data.startswith("personal_works:"))
async def cb_personal_works(event: Message | CallbackQuery, db: Connection):
    period = int(event.data.split(":")[1]) if isinstance(event, CallbackQuery) else 1
    rows: list[Row] = await get_user_period_works(
        db=db, tg_id=event.from_user.id, period=period
    )

    if not rows:
        await event.answer(
            f"За {'сегодня' if period == 1 else 'последнюю неделю'} у тебя не было ни 1 работы"
        )
        return

    blocks: list[str] = [
        f"<b>Мои работы за {'сегодня' if period == 1 else 'неделю'}</b>"
    ]
    for r in rows:
        date = datetime.fromisoformat(r["date"]).strftime("%d.%m")
        blocks.append(
            f"📊 <b>{r['subject'].title()} | Оценка: {r['mark']}</b> (вес: {r['weight']}) | 🗓 {date}\n"
            f"└ <i>Тип:</i> {r['type']}\n"
            f"└ <i>Тема:</i> {r['title']}"
        )
    if isinstance(event, Message):
        await event.answer(
            "\n\n".join(blocks), reply_markup=back_kb(callback="personal_works")
        )
    else:
        await event.message.edit_text(
            "\n\n".join(blocks),
            reply_markup=back_kb(callback="personal_works"),
        )
        await event.answer()


@router.callback_query(F.data == "personal_controls")
async def cb_personal_controls(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_user_controls(db=db, tg_id=callback.from_user.id)

    if not rows:
        await callback.answer(
            "У тебя давно не было контрольных и самостоятельных работ"
        )
        return

    blocks: list[str] = ["<b>Мои последние кр/ср</b>"]
    for r in rows:
        date = datetime.fromisoformat(r["date"]).strftime("%d.%m")
        blocks.append(
            f"📊 <b>{r['subject'].title()} | Оценка: {r['mark']}</b> (вес: {r['weight']}) | 🗓 {date}\n"
            f"└ <i>Тип:</i> {r['type']}\n"
            f"└ <i>Тема:</i> {r['title']}"
        )
    await callback.message.edit_text(
        "\n\n".join(blocks), reply_markup=personal_controls_kb()
    )
    await callback.answer()

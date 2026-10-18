import logging
import math
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from database.get_school_data import (
    get_user_latest_works,
    get_user_marks,
    get_user_period_marks,
)
from filters.activity_filter import IsActiveFilter
from keyboards.common_menus import back_kb
from keyboards.personal_marks_kbs import (
    personal_final_kb,
    personal_latest_kb,
    personal_marks_kb,
    personal_menu,
)

router = Router()
logger = logging.getLogger(__name__)


@router.message(Command("my_menu"), IsActiveFilter())
@router.callback_query(F.data == "personal_menu", IsActiveFilter())
async def cmd_my_menu(event: Message | CallbackQuery):
    is_message = isinstance(event, Message)
    # Можно наполнить сообщение объяснениями каждой кнопки каждого действия
    text = f"<b>{'Мои оценки':^90}</b>\n\nВыбери, что ты хочешь узнать"
    if is_message:
        await event.answer(text, reply_markup=personal_menu())
    else:
        await event.message.edit_text(text, reply_markup=personal_menu())
        await event.answer()


@router.message(Command("my_marks"), IsActiveFilter())
@router.callback_query(F.data == "personal_marks", IsActiveFilter())
async def cmd_my_marks(event: Message | CallbackQuery, db: Connection):
    is_message = isinstance(event, Message)

    rows: list[Row] = await get_user_marks(db=db, tg_id=event.from_user.id)
    blocks: list[str] = []
    for subject, marks, wa_score in rows:
        total = math.floor(float(wa_score) + 0.5)
        blocks.append(
            f"<b>{subject} — {wa_score} (ср.взвеш) — {total}</b>\n<i>Оценки: {marks}</i>"
        )

    text = f"<b>{'Мои оценки':^90}</b>\n\n{'\n\n'.join(blocks)}"
    if is_message:
        await event.answer(text, reply_markup=personal_marks_kb())
    else:
        await event.message.edit_text(text, reply_markup=personal_marks_kb())
        await event.answer()


@router.message(Command("my_marks_table"), IsActiveFilter())
@router.callback_query(F.data == "personal_marks_table", IsActiveFilter())
async def cmd_my_marks_table(event: Message | CallbackQuery, db: Connection):
    is_message = isinstance(event, Message)

    rows: list[Row] = await get_user_marks(db=db, tg_id=event.from_user.id)
    max_subject_len: int = max(len(row["subject"]) for row in rows)
    lines: list[str] = [
        f"<b>{'Предмет':<{max_subject_len}} | {'Оценка':<25} | Ср.вз</b>"
    ]

    for r in rows:
        lines.append(
            f"{r['subject']:<{max_subject_len}} | {r['marks']:<25} | {r['wa_score']}"
        )

    text = f"<b>{'Мои оценки'.center(90)}</b>\n\n<pre>{'\n'.join(lines)}</pre>"
    if is_message:
        await event.answer(text, reply_markup=back_kb(callback="personal_marks"))
    else:
        await event.message.edit_text(
            text, reply_markup=back_kb(callback="personal_marks")
        )
        await event.answer()


def get_total_marks(rows: list[Row]) -> list[str]:
    max_subject_len: int = max(len(row["subject"]) for row in rows)
    lines: list[str] = [f"<b>{'Предмет':<{max_subject_len}} | {'Ср.вз':^6} | Итог</b>"]
    for r in rows:
        total = math.floor(float(r["wa_score"]) + 0.5)
        lines.append(
            f"{r['subject']:<{max_subject_len}} | {r['wa_score']:^6} | {total}"
        )
    return lines


def get_absolute_score(rows: list[Row]) -> float:
    totals = [math.floor(float(r["wa_score"]) + 0.5) for r in rows]
    return sum(totals) / len(totals)


def get_count_marks(rows: list[Row]) -> dict[str, int]:
    marks: list[int] = [math.floor(float(r["wa_score"]) + 0.5) for r in rows]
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


@router.message(Command("my_final"), IsActiveFilter())
@router.callback_query(F.data == "personal_final", IsActiveFilter())
async def cmd_personal_final(event: Message | CallbackQuery, db: Connection):
    """Что тут писать?
    1 Краткий список: предмет - ср.вз - итог балл
    2 Итоговый средний балл за все предметы
    3 Сколько каких оценок
    4 По каким предметам спорные баллы например 4,5 +-0,25 или по каким предметам не хватает 1 оценки для повышения балла
    Для таких предметов показывать сколько уроков осталось
    Как реализовать?
    Функция get_user_marks возвращает нужные значения. Сделать функции прогнозов и аналитики
    """
    is_message = isinstance(event, Message)

    raw_marks: list[Row] = await get_user_marks(db=db, tg_id=event.from_user.id)
    results: list[str] = [f"<b>{'Четвертные оценки'.center(90)}</b>\n\n"]

    total_marks = f"<pre>{'\n'.join(get_total_marks(raw_marks))}</pre>\n\n"
    results.append(total_marks)

    absolute_score = f"Общий средний балл {get_absolute_score(raw_marks)}\n"
    results.append(absolute_score)

    count_marks = f"{'\n'.join(get_count_marks(raw_marks))}\n\n"
    results.append(count_marks)
    if is_message:
        await event.answer("".join(results), reply_markup=personal_final_kb())
    else:
        await event.message.edit_text(
            "".join(results), reply_markup=personal_final_kb()
        )
        await event.answer()


@router.message(Command("my_latest"), IsActiveFilter())
@router.callback_query(F.data == "personal_latest_menu")
async def cmd_my_latest(event: Message | CallbackQuery):
    is_message = isinstance(event, Message)
    if is_message:
        await event.answer(
            "Меню моих последних работ", reply_markup=personal_latest_kb()
        )
    else:
        await event.message.edit_text(
            "Меню моих последних работ", reply_markup=personal_latest_kb()
        )
        await event.answer()


@router.callback_query(
    F.data.in_({"personal_today", "personal_week"}), IsActiveFilter()
)
async def cb_latest_marks(callback: CallbackQuery, db: Connection):
    period_str = callback.data.split("_")[1]
    period = 1 if period_str == "today" else 7
    rows: list[Row] = await get_user_period_marks(
        db=db, tg_id=callback.from_user.id, period=period
    )
    blocks: list[str] = []
    for subject, mark, weight, type, title, date in rows:
        date = datetime.fromisoformat(date).strftime("%d.%m")
        blocks.append(
            f"📊 <b>{subject.title()} | Оценка: {mark}</b> (вес: {weight}) | 🗓 {date}\n"
            f"└ <i>Тип:</i> {type}\n"
            f"└ <i>Тема:</i> {title}"
        )
    if blocks:
        text = f"<b>Мои оценки за неделю</b>\n\n\n{'\n\n'.join(blocks)}"
    else:
        text = f"За {'сегодня' if period == 1 else 'последнюю неделю'} у тебя не получено ни 1 оценки"
    await callback.message.edit_text(
        text, reply_markup=back_kb(callback="personal_latest_menu")
    )
    await callback.answer()


@router.callback_query(F.data == "personal_latest_works")
async def cb_latest_works(callback: CallbackQuery, db: Connection):
    rows = await get_user_latest_works(db=db, tg_id=callback.from_user.id)
    blocks: list[str] = []
    for subject, mark, weight, type, title, date in rows:
        date = datetime.fromisoformat(date).strftime("%d.%m")
        blocks.append(
            f"📊 <b>{subject.title()} | Оценка: {mark}</b> (вес: {weight}) | 🗓 {date}\n"
            f"└ <i>Тип:</i> {type}\n"
            f"└ <i>Тема:</i> {title}"
        )
    if blocks:
        text = f"<b>Последние кр и ср</b>\n\n\n{'\n\n'.join(blocks)}"
    else:
        text = "У тебя давно не было контрольных и самостоятельных работ"
    await callback.message.edit_text(
        text, reply_markup=back_kb(callback="personal_latest_menu")
    )
    await callback.answer()


@router.message(F.text.startswith("/"), F.text.contains("my_"), ~IsActiveFilter())
@router.callback_query(F.data.contains("personal_"), ~IsActiveFilter())
async def on_inactive_account(event: Message | CallbackQuery):
    await event.answer("Твой аккаунт не активирован. Для активации /activate")

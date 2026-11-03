import logging
import math
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from database.get_school_data import (
    get_class_controls,
    get_class_final,
    get_class_marks,
    get_class_period_works,
)
from keyboards.class_marks_kbs import (
    class_controls_kb,
    class_final_kb,
    class_marks_kb,
    class_menu,
    class_works_kb,
)
from keyboards.common_menus import back_kb
from middlewares.get_anonymity_mw import GetAnonymityMiddleware

router = Router()
router.message.middleware(GetAnonymityMiddleware())
router.callback_query.middleware(GetAnonymityMiddleware())
logger = logging.getLogger(__name__)


@router.message(Command("class"))
@router.callback_query(F.data == "class_menu")
async def cmd_class_menu(event: Message | CallbackQuery):
    text = "<b>Меню класса</b>\n\nВыбери, что ты хочешь узнать"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=class_menu())
    else:
        await event.message.edit_text(text, reply_markup=class_menu())
        await event.answer()


@router.message(Command("class_marks"))
@router.callback_query(F.data == "class_marks")
async def cmd_class_marks(event: Message | CallbackQuery, db: Connection):
    rows: list[Row] = await get_class_marks(db=db)

    if not rows:
        await event.answer("По какой-то причине оценки не найдены")
        logger.warning(
            "Пользователь не смог получить оценки класса\n"
            f"Id: {event.from_user.id} | User: {event.from_user.username} | Name: {event.from_user.first_name}"
        )
        return

    persons: dict[dict] = {}
    for r in rows:
        if r["person_id"] not in persons:
            persons[r["person_id"]] = {"name": r["name"], "subjects": []}
        persons[r["person_id"]]["subjects"].append((r["subject"], r["wa_score"]))

    subject_len: int = max(len(row["subject"]) for row in rows)
    wa_len = final_len = 6
    blocks: list[str] = []

    for p in persons.values():
        subjects: list[str] = []
        for subject, wa in p["subjects"]:
            subjects.append(
                f"{subject:<{subject_len}} | {wa:<{wa_len}.2f} | {math.floor(wa + 0.5):<{final_len}}"
            )
        blocks.append(
            f"<b>{p['name']}</b>\n"
            f"<pre>{'Предмет':<{subject_len}} | {'Взвеш':<{wa_len}} | {'Итог':<{final_len}}\n"
            f"{'\n'.join(subjects)}</pre>"
        )

    # Сделать пагинацию (перелистывание через инлайн)
    text = f"<b>Оценки всех учеников</b>\n\n{'\n'.join(blocks[:5])}"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=class_marks_kb())
    else:
        await event.message.edit_text(text, reply_markup=class_marks_kb())
        await event.answer()


@router.message(Command("class_works"))
@router.callback_query(F.data == "class_works")
async def cmd_class_works_menu(event: Message | CallbackQuery):
    text = "<b>Работы класса</b>\n\nВыбери, что ты хочешь узнать"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=class_works_kb())
    else:
        await event.message.edit_text(text, reply_markup=class_works_kb())
        await event.answer()


@router.callback_query(F.data.startswith("class_works:"))
async def cb_class_works(callback: CallbackQuery, db: Connection):
    period = int(callback.data.split(":")[1])
    rows: list[Row] = await get_class_period_works(db=db, period=period)

    if not rows:
        await callback.answer(
            f"За {'сегодня' if period == 1 else 'последнюю неделю'} у класса не было ни 1 работы"
        )
        return

    blocks: list[str] = ["<b>Последние работы класса</b>"]
    for r in rows:
        date = datetime.fromisoformat(r["date"]).strftime("%d.%m")
        blocks.append(
            f"Предмет: {r['subject']}\n"
            f"Дата: {date} | Вес: {r['weight']} | Средний балл: <i>{r['wa_score']:.2f}</i>\n"
            f"✔Оценок: {r['c_marks']}  |  ✔Пятерок: {r['c_fives']}  |  ✔Четверок: {r['c_fours']}\n"
            f"✔Троек: {r['c_threes']}  |  ✔Двоек: {r['c_twos']}  |  ✔Единиц: {r['c_ones']}"
        )
    await callback.message.edit_text(
        "\n\n".join(blocks), reply_markup=back_kb(callback="class_works")
    )
    await callback.answer()


@router.callback_query(F.data.startswith("class_controls"))
async def cb_class_controls(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_class_controls(db=db)

    if not rows:
        await callback.answer("У класса не было ни 1 работы за последнее время")
        return

    blocks: list[str] = ["<b>Последние контрольные класса</b>"]
    for r in rows:
        date = datetime.fromisoformat(r["date"]).strftime("%d.%m")
        blocks.append(
            f"Предмет: {r['subject']}\n"
            f"Дата: {date} | Вес: <b>{r['weight']}</b> | Средний балл: <i>{r['wa_score']:.2f}</i>\n"
            f"✔Оценок: {r['c_marks']}  |  ✔Пятерок: {r['c_fives']}  |  ✔Четверок: {r['c_fours']}\n"
            f"✔Троек: {r['c_threes']}  |  ✔Двоек: {r['c_twos']}  |  ✔Единиц: {r['c_ones']}"
        )
    await callback.message.edit_text(
        "\n\n".join(blocks), reply_markup=class_controls_kb()
    )
    await callback.answer()


@router.message(Command("class_final"))
@router.callback_query(F.data == "class_final")
async def cmd_class_final(event: Message | CallbackQuery, db: Connection):
    rows: list[Row] = await get_class_final(db=db, tg_id=event.from_user.id)

    if not rows:
        await event.answer("По какой-то причине четвертные оценки класса не найдены")
        logger.warning(
            "Пользователь не смог получить четвертные оценки класса\n"
            f"Id: {event.from_user.id} | User: {event.from_user.username} | Name: {event.from_user.first_name}"
        )
        return

    subject_len: int = max(len(row["subject"]) for row in rows)
    lines: list[str] = [
        f"{'Предмет':<{subject_len}} | {'Ср в классе':<12} | {'Твой':<4} | Разница"
    ]
    for r in rows:
        sub_str = f"{r['subject']:<{subject_len}}"

        if r["class_avg"] is None:
            lines.append(
                f"{sub_str} | {'Нет оценок':<12} | {'—':<4} | —"
            )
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
        await event.message.edit_text(text, reply_markup=class_final_kb())
        await event.answer()

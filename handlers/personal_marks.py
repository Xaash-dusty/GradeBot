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

    blocks: list[str] = ["<b>Все мои оценки</b>"]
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
    # TODO Вместо фиксированной длины столбца "оценки" вычислять по максимальной ширине
    # И проверять возможность добавить столбец "Итог" если ширина позволяет (максимальная ширина 55)
    rows: list[Row] = await get_user_marks(db=db, tg_id=event.from_user.id)

    if not rows:
        await event.answer("По какой-то причине оценки не найдены")
        logger.warning(
            "Пользователь не смог получить свои оценки\n"
            f"Id: {event.from_user.id} | User: {event.from_user.username} | Name: {event.from_user.first_name}"
        )
        return

    subject_len: int = max(len(row["subject"].split(" ")[0]) for row in rows)
    marks_len: int = max(*(len(row["marks"]) for row in rows), 6)
    # Максимальная ширина таблицы - 55, предмета - 14, оценок - 29
    # В таком случае вычтя разделители получится минимум 6 символов на средние балл и итог

    if marks_len >= 28:
        # 6 символов
        lines: list[str] = [
            f"{'Предмет':<{subject_len}} | {'Оценки':<{marks_len}} | Итог"
        ]
        tail_template = "{wa_score:.2f}={total}"
    elif marks_len >= 25:
        # 4+3+1 = 8 символов
        lines: list[str] = [
            f"{'Предмет':<{subject_len}} | {'Оценки':<{marks_len}} | Балл | 💯"
        ]
        tail_template = "{wa_score:.2f} | {total}"
    else:
        # 4+3+4 = 11 символов
        lines: list[str] = [
            f"{'Предмет':<{subject_len}} | {'Оценки':<{marks_len}} | Балл | Итог"
        ]
        tail_template = "{wa_score:.2f} | {total:<4}"

    for r in rows:
        sub: str = r["subject"].split(" ")[0]
        wa_score = float(r['wa_score'])
        total: int = math.floor(wa_score + 0.5)

        tail: str = tail_template.format(wa_score=wa_score, total=total)

        lines.append(
            f"{sub:<{subject_len}} | {r['marks']:<{marks_len}} | {tail}"
        )

    text = f"<b>Мои оценки</b>\n\n<pre>{'\n'.join(lines)}</pre>"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=personal_marks_table_kb())
    else:
        await event.message.edit_text(text, reply_markup=personal_marks_table_kb())
        await event.answer()


def get_total_marks(rows: list[Row], totals: list[int]) -> list[str]:
    subject_len: int = max(len(row["subject"]) for row in rows)
    lines: list[str] = [
        f"{'Предмет':<{subject_len}} | {'Ср':<12} | {'Взвеш':<7} | Итог"
    ]
    for r, total in zip(rows, totals):
        sub_str = f"{r['subject']:<{subject_len}}"
        avg_str = f"{r['avg_score']:.2f}" if total else "Нет оценок"
        wa_str = f"{r['wa_score']:.2f}" if total else "—"

        lines.append(
            f"{sub_str} | {avg_str:<12} | {wa_str:<7} | {total if total else '—'}"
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
        result.append(f"Пятерок — {fives}")
    if fours:
        result.append(f"Четверок — {fours}")
    if threes:
        result.append(f"Троек — {threes}")
    if twos:
        result.append(f"Двоек — {twos}")
    if ones:
        result.append(f"Единиц — {ones}")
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

    blocks: list[str] = ["<b>Мои четвертные оценки</b>"]
    totals: list[int | None] = [
        math.floor(float(r["wa_score"]) + 0.5) if r["wa_score"] is not None else None
        for r in rows
    ]
    clean_totals: list[int] = list(filter(lambda x: x is not None, totals))

    total_marks = f"<pre>{'\n'.join(get_total_marks(rows, totals))}</pre>"
    blocks.append(total_marks)

    absolute_score = f"Итоговый средний балл {sum(clean_totals) / len(clean_totals)}"
    blocks.append(absolute_score)

    count_marks = f"{'\n'.join(get_count_marks(clean_totals))}"
    blocks.append(f"Кол-во оценок:\n{count_marks}")
    if isinstance(event, Message):
        await event.answer("\n\n".join(blocks), reply_markup=personal_final_kb())
    else:
        await event.message.edit_text(
            "\n\n".join(blocks), reply_markup=personal_final_kb()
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

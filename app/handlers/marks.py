import logging
import math

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from app.database.get_school_data import (
    get_class_final,
    get_class_marks,
    get_user_final,
    get_user_marks,
)
from app.keyboards.marks_kbs import (
    class_all_marks_kb,
    class_final_kb,
    class_marks_menu,
    main_marks_menu,
    personal_all_marks_kb,
    personal_final_kb,
    personal_marks_menu,
)

router = Router()
logger = logging.getLogger(__name__)


@router.message(Command("marks"))
@router.callback_query(F.data == "marks_menu")
async def cmd_marks_menu(event: Message | CallbackQuery):
    text = "<b>Глобальное меню оценок</b>\n\nВыбери, что ты хочешь узнать"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=main_marks_menu())
    else:
        await event.answer()
        await event.message.edit_text(text, reply_markup=main_marks_menu())


@router.message(Command("my_marks"))
@router.callback_query(F.data.startswith("personal_marks_menu"))
async def cmd_personal_marks_menu(event: Message | CallbackQuery):
    text = "<b>Меню твоих оценок</b>\n\nВыбери, что ты хочешь узнать"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=personal_marks_menu())
    else:
        await event.answer()
        data: list[str] = event.data.split(":")
        if len(data) > 1 and data[1] == "new_msg":
            await event.message.answer(text, reply_markup=personal_marks_menu())
        else:
            await event.message.edit_text(text, reply_markup=personal_marks_menu())


@router.callback_query(F.data == "personal_marks")
async def cmd_personal_marks(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_user_marks(db=db, tg_id=callback.from_user.id)

    if not rows:
        await callback.answer("По какой-то причине оценки не найдены", show_alert=True)
        logger.warning(
            "Пользователь не смог получить свои оценки\n"
            f"ID: {callback.from_user.id} | User: {callback.from_user.username} | Name: {callback.from_user.first_name}"
        )
        return

    blocks: list[str] = ["<b>Твои оценки</b>"]
    for r in rows:
        total = math.floor(float(r["wa_score"]) + 0.5)
        blocks.append(
            f"<b>{r['subject']} — {r['wa_score']:.2f} (ср.взвеш) — {total}</b>\n<i>Оценки: {r['marks']}</i>"
        )

    await callback.message.edit_text(
        "\n\n".join(blocks), reply_markup=personal_all_marks_kb(is_table=False)
    )
    await callback.answer()


@router.callback_query(F.data == "personal_marks_table")
async def cmd_personal_marks_table(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_user_marks(db=db, tg_id=callback.from_user.id)

    if not rows:
        await callback.answer("По какой-то причине оценки не найдены", show_alert=True)
        logger.warning(
            "Пользователь не смог получить свои оценки\n"
            f"ID: {callback.from_user.id} | User: {callback.from_user.username} | Name: {callback.from_user.first_name}"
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
        wa_score = float(r["wa_score"])
        total: int = math.floor(wa_score + 0.5)

        tail: str = tail_template.format(wa_score=wa_score, total=total)

        lines.append(f"{sub:<{subject_len}} | {r['marks']:<{marks_len}} | {tail}")

    await callback.answer()
    await callback.message.edit_text(
        f"<b>Твои оценки</b>\n\n<pre>{'\n'.join(lines)}</pre>",
        reply_markup=personal_all_marks_kb(is_table=True),
    )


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
    result: list[str] = [f"<b>Всего — {fives + fours + threes + twos + ones}</b>"]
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

    absolute_score = (
        f"Итоговый средний балл <b>{sum(clean_totals) / len(clean_totals):.2f}</b>"
    )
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


@router.message(Command("class_marks"))
@router.callback_query(F.data.startswith("class_marks_menu"))
async def cmd_class_marks_menu(event: Message | CallbackQuery):
    text = "<b>Меню оценок класса</b>\n\nВыбери, что ты хочешь узнать"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=class_marks_menu())
    else:
        await event.answer()
        data: list[str] = event.data.split(":")
        if len(data) > 1 and data[1] == "new_msg":
            await event.message.answer(text, reply_markup=class_marks_menu())
        else:
            await event.message.edit_text(text, reply_markup=class_marks_menu())


@router.callback_query(F.data == "class_marks")
async def cmd_class_marks(callback: Message | CallbackQuery, db: Connection):
    rows: list[Row] = await get_class_marks(db=db)

    if not rows:
        await callback.answer("По какой-то причине оценки не найдены", show_alert=True)
        logger.warning(
            "Пользователь не смог получить оценки класса\n"
            f"ID: {callback.from_user.id} | User: {callback.from_user.username} | Name: {callback.from_user.first_name}"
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
    await callback.message.edit_text(
        f"<b>Оценки класса</b>\n\n{'\n'.join(blocks[:5])}",
        reply_markup=class_all_marks_kb(),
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

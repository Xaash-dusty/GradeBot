import logging
import math

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from app.database.school.marks import get_class_marks, get_user_marks
from app.keyboards.marks import (
    class_all_marks_kb,
    class_marks_menu,
    main_marks_menu,
    personal_all_marks_kb,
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
async def cmd_class_marks(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_class_marks(db=db)

    if not rows:
        await callback.answer("По какой-то причине оценки не найдены", show_alert=True)
        logger.warning(
            "Пользователь не смог получить оценки класса\n"
            f"ID: {callback.from_user.id} | User: {callback.from_user.username} | Name: {callback.from_user.first_name}"
        )
        return

    persons: dict[int, dict] = {}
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

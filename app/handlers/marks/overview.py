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
from app.middlewares.smart_reply import ReplyFunc
from app.texts.marks import get_personal_marks_info

router = Router()
logger = logging.getLogger(__name__)


@router.message(Command("marks"))
@router.callback_query(F.data == "marks_menu")
async def cmd_marks_menu(event: Message | CallbackQuery, reply: ReplyFunc):
    text = (
        "<b>Оценки</b>\n\n"
        "Здесь ты можешь посмотреть свои оценки или узнать, как дела у класса.\n\n"
        "Выбирай нужный раздел."
    )

    await reply(text=text, markup=main_marks_menu())


@router.message(Command("my_marks"))
@router.callback_query(F.data.startswith("personal_marks_menu"))
async def cmd_personal_marks_menu(event: Message | CallbackQuery, reply: ReplyFunc):
    text = (
        "<b>Твои оценки</b>\n\n"
        "Посмотри все свои оценки, выбери отдельный предмет "
        "или открой сводку со средними и итоговыми оценками."
    )

    edit = True
    if isinstance(event, CallbackQuery):
        data: list[str] = event.data.split(":")
        edit: bool = len(data) > 1 and data[1] == "edit"

    await reply(text=text, markup=personal_marks_menu(), edit=edit)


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

    text: str = get_personal_marks_info(rows)

    await callback.answer()
    await callback.message.edit_text(
        text, reply_markup=personal_all_marks_kb(is_table=False)
    )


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

    subject_len: int = max(*(len(r["subject"].split(" ")[0]) for r in rows), 7)
    marks_len: int = max(*(len(r["marks"]) for r in rows if r["marks"]), 10)

    lines: list[str] = [
        f" № | {'Предмет':<{subject_len}} | {'Оценки':<{marks_len}} | Балл"
    ]

    for n, r in enumerate(rows, start=1):
        sub: str = r["subject"].split()[0]
        marks: str = r["marks"] or "Нет оценок"
        wa_score: float = r["wa_score"]

        lines.append(
            f"{n:2} | {sub:<{subject_len}} | {marks:<{marks_len}} | {f'{wa_score:.2f}' if wa_score else '—'}"
        )

    await callback.answer()
    await callback.message.edit_text(
        f"📚 <b>Твои оценки (таблица)</b>\n\n<pre>{'\n'.join(lines)}</pre>",
        reply_markup=personal_all_marks_kb(is_table=True),
    )


@router.message(Command("class_marks"))
@router.callback_query(F.data.startswith("class_marks_menu"))
async def cmd_class_marks_menu(event: Message | CallbackQuery, reply: ReplyFunc):
    text = (
        "<b>Оценки класса</b>\n\n"
        "Посмотри оценки одноклассников, выбери конкретный предмет "
        "или сравни свои результаты с классом."
    )

    edit = True
    if isinstance(event, CallbackQuery):
        data: list[str] = event.data.split(":")
        edit: bool = len(data) > 1 and data[1] == "edit"

    await reply(text=text, markup=class_marks_menu(), edit=edit)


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

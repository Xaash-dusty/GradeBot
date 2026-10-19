import logging
import math

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from database.get_school_data import get_class_final, get_class_marks
from keyboards.class_marks_kbs import class_latest_kb, class_menu
from keyboards.common_menus import back_kb
from middlewares.get_anonymity_mw import GetAnonymityMiddleware

router = Router()
router.message.middleware(GetAnonymityMiddleware())
router.callback_query.middleware(GetAnonymityMiddleware())

logger = logging.getLogger(__name__)


@router.message(Command("class_menu"))
@router.callback_query(F.data == "class_menu")
async def cmd_class_menu(event: Message | CallbackQuery):
    is_message = isinstance(event, Message)
    if is_message:
        await event.answer("Меню класса", reply_markup=class_menu())
    else:
        await event.message.edit_text("Меню класса", reply_markup=class_menu())
        await event.answer()


@router.message(Command("class_marks"))
@router.callback_query(F.data == "class_marks")
async def cmd_class_marks(event: Message | CallbackQuery, db: Connection):
    """Фигня, не работает"""
    is_message = isinstance(event, Message)
    rows: list[Row] = await get_class_marks(db=db)
    max_subject_len: int = max(len(row["subject"]) for row in rows)
    persons: dict[dict] = {}
    blocks: list[str] = []

    for name, p_id, subject, wa_score in rows:
        if p_id not in persons:
            persons[p_id] = {"name": name, "subjects": []}
        persons[p_id]["subjects"].append((subject, wa_score))
        logger.debug(f"{p_id} - {persons[p_id]}")

    for p in persons.values():
        name = p["name"]
        blocks.append(
            f"<b>{name}</b>\n<pre>{'Предмет':<{max_subject_len}} | {'Ср':^4} | Итог\n"
            f"{'\n'.join(f'<i>{s:<{max_subject_len}}</i> | {m:^4.2f} | {math.floor(m + 0.5)}' for s, m in p['subjects'])}</pre>"
        )

    # Сделать пагинацию (перелистывание через инлайн)
    text = f"<b>Оценки всех учеников</b>\n\n\n{'\n\n'.join(blocks[: len(blocks) // 4])}"
    if is_message:
        await event.answer(text, reply_markup=class_menu())
    else:
        await event.message.edit_text(text, reply_markup=class_menu())
        await event.answer()


@router.message(Command("class_latest"))
@router.callback_query(F.data == "class_latest_menu")
async def cmd_class_latest(event: Message | CallbackQuery):
    is_message = isinstance(event, Message)
    if is_message:
        await event.answer(
            "Последние оценки и работы класса (Меню)", reply_markup=class_latest_kb()
        )
    else:
        await event.message.edit_text(
            "Последние оценки и работы класса (Меню)", reply_markup=class_latest_kb()
        )
        await event.answer()


@router.message(Command("class_latest_works"))
@router.callback_query(F.data == "class_latest_works")
async def cmd_class_latest_works(event: Message | CallbackQuery):
    is_message = isinstance(event, Message)
    if is_message:
        await event.answer(
            "Последние кр/ср класса", reply_markup=back_kb(callback="class_latest_menu")
        )
    else:
        await event.message.edit_text(
            "Последние кр/ср класса", reply_markup=back_kb(callback="class_latest_menu")
        )
        await event.answer()


@router.message(Command("class_final"))
@router.callback_query(F.data == "class_final")
async def cmd_class_final(event: Message | CallbackQuery, db: Connection):
    is_message = isinstance(event, Message)
    rows: list[Row] = await get_class_final(db=db, tg_id=event.from_user.id)
    max_subject_len: int = max(len(row["subject"]) for row in rows)
    lines: list[str] = [
        f"<b>{'Предмет':<{max_subject_len}} | {'Ср в классе':<12} | Твой ср балл</b>"
    ]
    for subject, class_avg, my_avg in rows:
        lines.append(
            f"{subject:<{max_subject_len}} | {class_avg:<12.2f} | {my_avg:.2f}"
        )

    text = f"<b>{'Четвертные оценки класса'}</b>\n\n<pre>{'\n'.join(lines)}</pre>"
    if is_message:
        await event.answer(text, reply_markup=back_kb(callback="class_menu"))
    else:
        await event.message.edit_text(text, reply_markup=back_kb(callback="class_menu"))
        await event.answer()


@router.message(Command("class_subject"))
@router.callback_query(F.data.startswith("class_subject"))
async def cmd_class_subject(event: Message | CallbackQuery):
    is_message = isinstance(event, Message)
    if is_message:
        await event.answer(
            "Оценки класса по предмету", reply_markup=back_kb(callback="class_menu")
        )
    else:
        await event.message.edit_text(
            "Оценки класса по предмету",
            reply_markup=back_kb(callback="class_menu"),
        )
        await event.answer()

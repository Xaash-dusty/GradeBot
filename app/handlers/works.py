from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from app.database.school.works import (
    get_class_controls,
    get_class_period_works,
    get_user_controls,
    get_user_period_works,
)
from app.keyboards.works import (
    class_controls_kb,
    class_works_kb,
    class_works_menu,
    main_works_menu,
    personal_controls_kb,
    personal_works_kb,
    personal_works_menu,
)

router = Router()


@router.message(Command("works"))
@router.callback_query(F.data == "works_menu")
async def cmd_marks_menu(event: Message | CallbackQuery):
    text = (
        "<b>Работы</b>\n\n"
        "Здесь можно посмотреть свои работы и работы класса.\n\n"
        "Выбирай нужный раздел."
    )
    if isinstance(event, Message):
        await event.answer(text, reply_markup=main_works_menu())
    else:
        await event.answer()
        await event.message.edit_text(text, reply_markup=main_works_menu())


@router.message(Command("my_works"))
@router.callback_query(F.data == "personal_works_menu")
async def cmd_personal_works_menu(event: Message | CallbackQuery):
    text = (
        "<b>Твои работы</b>\n\n"
        "Посмотри работы за сегодня или последнюю неделю, "
        "а также последние контрольные и самостоятельные."
    )
    if isinstance(event, Message):
        await event.answer(text, reply_markup=personal_works_menu())
    else:
        await event.answer()
        await event.message.edit_text(text, reply_markup=personal_works_menu())


@router.message(Command("today"))
@router.callback_query(F.data.startswith("personal_works:"))
async def cb_personal_works(event: Message | CallbackQuery, db: Connection):
    # TODO Если выбраны работы за неделю то красиво группировать и озаглавливать группы для каждой даты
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
        f"<b>Твои работы за {'сегодня' if period == 1 else 'неделю'}</b>"
    ]
    for r in rows:
        date = datetime.fromisoformat(r["date"]).strftime("%d.%m")
        blocks.append(
            f"📊 <b>{r['subject'].title()} | Оценка: {r['mark']}</b> (вес: {r['weight']}) | 🗓 {date}\n"
            f"└ <i>Тип:</i> {r['type']}\n"
            f"└ <i>Тема:</i> {r['title']}"
        )
    if isinstance(event, Message):
        await event.answer("\n\n".join(blocks), reply_markup=personal_works_kb(period))
    else:
        await event.answer()
        await event.message.edit_text(
            "\n\n".join(blocks), reply_markup=personal_works_kb(period)
        )


@router.callback_query(F.data == "personal_controls")
async def cb_personal_controls(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_user_controls(db=db, tg_id=callback.from_user.id)

    if not rows:
        await callback.answer(
            "У тебя давно не было контрольных и самостоятельных работ"
        )
        return

    blocks: list[str] = ["<b>Твои последние кр/ср</b>"]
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


@router.message(Command("class_works"))
@router.callback_query(F.data == "class_works_menu")
async def cmd_class_works_menu(event: Message | CallbackQuery):
    text = (
        "<b>Работы класса</b>\n\n"
        "Посмотри работы за сегодня или последние 3 дня, "
        "а также последние контрольные и самостоятельные класса."
    )
    if isinstance(event, Message):
        await event.answer(text, reply_markup=class_works_menu())
    else:
        await event.answer()
        await event.message.edit_text(text, reply_markup=class_works_menu())


@router.callback_query(F.data.startswith("class_works:"))
async def cb_class_works(callback: CallbackQuery, db: Connection):
    # TODO Если выбраны работы за 3 дня то красиво группировать и озаглавливать группы для каждой даты
    period = int(callback.data.split(":")[1])
    rows: list[Row] = await get_class_period_works(db=db, period=period)

    if not rows:
        await callback.answer(
            f"За {'сегодня' if period == 1 else '3 дня'} у класса не было ни 1 работы"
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
        "\n\n".join(blocks), reply_markup=class_works_kb(period)
    )
    await callback.answer()


@router.message(Command("controls"))
@router.callback_query(F.data.startswith("class_controls"))
async def cb_class_controls(event: Message | CallbackQuery, db: Connection):
    rows: list[Row] = await get_class_controls(db=db)

    if not rows:
        await event.answer("У класса не было ни 1 работы за последнее время")
        return

    blocks: list[str] = ["<b>Последние кр/ср класса</b>"]
    for r in rows:
        date = datetime.fromisoformat(r["date"]).strftime("%d.%m")
        blocks.append(
            f"Предмет: {r['subject']}\n"
            f"Дата: {date} | Вес: <b>{r['weight']}</b> | Средний балл: <i>{r['wa_score']:.2f}</i>\n"
            f"✔Оценок: {r['c_marks']}  |  ✔Пятерок: {r['c_fives']}  |  ✔Четверок: {r['c_fours']}\n"
            f"✔Троек: {r['c_threes']}  |  ✔Двоек: {r['c_twos']}  |  ✔Единиц: {r['c_ones']}"
        )
    if isinstance(event, Message):
        await event.answer("\n\n".join(blocks), reply_markup=class_controls_kb())
    else:
        await event.message.edit_text(
            "\n\n".join(blocks), reply_markup=class_controls_kb()
        )
        await event.answer()

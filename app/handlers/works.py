import logging
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiosqlite import Connection, Row

from app.database.school.works import (
    get_class_controls,
    get_class_period_works,
    get_personal_controls,
)
from app.keyboards.works import (
    class_controls_kb,
    class_works_kb,
    class_works_menu,
    main_works_menu,
    personal_controls_kb,
    personal_works_menu,
)
from app.middlewares.smart_reply import ReplyFunc
from app.texts.works import get_personal_works_page

router = Router()
logger = logging.getLogger(__name__)


@router.message(Command("works"))
@router.callback_query(F.data == "works_menu")
async def cmd_marks_menu(event: Message | CallbackQuery, reply: ReplyFunc):
    text = (
        "<b>Работы</b>\n\n"
        "Здесь можно посмотреть свои работы и работы класса.\n\n"
        "Выбирай нужный раздел."
    )
    await reply(text=text, markup=main_works_menu())


@router.message(Command("my_works"))
@router.callback_query(F.data == "personal_works_menu")
async def cmd_personal_works_menu(event: Message | CallbackQuery, reply: ReplyFunc):
    text = (
        "<b>Твои работы</b>\n\n"
        "Посмотри результаты своих последних работ, "
        "а также последних контрольных и самостоятельных."
    )
    await reply(text=text, markup=personal_works_menu())


@router.callback_query(F.data == "personal_works")
async def cb_personal_works(callback: CallbackQuery, state: FSMContext, db: Connection):
    if not isinstance(callback.message, Message):
        await callback.answer()
        return

    rendered: tuple[str, InlineKeyboardMarkup] | None = await get_personal_works_page(
        tg_id=callback.from_user.id, db=db, state=state, page=0, force_reload=True
    )
    if rendered is None:
        await callback.answer("Твои работы пока не найдены", show_alert=True)
        logger.warning(
            "Пользователь не смог получить свои работы\n"
            f"ID: {callback.from_user.id} | User: {callback.from_user.username} | Name: {callback.from_user.first_name}"
        )
        return

    text, keyboard = rendered
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("personal_works:page:"))
async def cb_personal_works_page(
    callback: CallbackQuery, db: Connection, state: FSMContext
) -> None:
    if not isinstance(callback.message, Message) or not callback.data:
        await callback.answer()
        return

    try:
        page = int(callback.data.rsplit(":", 1)[1])
    except ValueError:
        await callback.answer("Не удалось открыть страницу", show_alert=True)
        return

    rendered: tuple[str, InlineKeyboardMarkup] | None = await get_personal_works_page(
        tg_id=callback.from_user.id, db=db, state=state, page=page, force_reload=False
    )
    if rendered is None:
        await callback.answer("Твои работы пока не найдены", show_alert=True)
        return

    text, keyboard = rendered
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data == "personal_controls")
async def cb_personal_controls(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_personal_controls(db=db, tg_id=callback.from_user.id)

    if not rows:
        await callback.answer(
            "У тебя давно не было контрольных и самостоятельных работ"
        )
        return

    blocks: list[str] = ["<b>Твои последние кр/ср</b>"]
    for r in rows:
        date = datetime.fromisoformat(r["date"]).strftime("%d.%m")
        blocks.append(
            f"📊 <b>{r['subject']} | Оценка: {r['mark']}</b> (вес: {r['weight']}) | 🗓 {date}\n"
            f"└ <i>Тип:</i> {r['type']}\n"
            f"└ <i>Тема:</i> {r['title']}"
        )
    await callback.message.edit_text(
        "\n\n".join(blocks), reply_markup=personal_controls_kb()
    )
    await callback.answer()


@router.message(Command("class_works"))
@router.callback_query(F.data == "class_works_menu")
async def cmd_class_works_menu(event: Message | CallbackQuery, reply: ReplyFunc):
    text = (
        "<b>Работы класса</b>\n\n"
        "Посмотри работы за сегодня или последние 3 дня, "
        "а также последние контрольные и самостоятельные класса."
    )
    await reply(text=text, markup=class_works_menu())


@router.callback_query(F.data.startswith("class_works:"))
async def cb_class_works(callback: CallbackQuery, db: Connection):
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
async def cb_class_controls(
    event: Message | CallbackQuery, reply: ReplyFunc, db: Connection
):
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

    await reply(text="\n\n".join(blocks), markup=class_controls_kb())

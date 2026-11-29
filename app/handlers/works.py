from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiosqlite import Connection

from app.callbacks.works import WorksMenu, WorksPag
from app.keyboards.works import class_works_menu, main_works_menu, personal_works_menu
from app.middlewares.smart_reply import ReplyFunc
from app.texts.works import get_class_works_page, get_personal_works_page

router = Router()


@router.message(Command("works"))
@router.callback_query(F.data == "works_menu")
async def cmd_works_menu(event: Message | CallbackQuery, reply: ReplyFunc):
    text = (
        "<b>Работы</b>\n\n"
        "Здесь можно посмотреть свои работы и работы класса.\n\n"
        "Выбирай нужный раздел."
    )
    await reply(text=text, markup=main_works_menu())


@router.message(Command("my_works"))
@router.callback_query(WorksMenu.filter(~F.is_class))
async def cmd_personal_works_menu(
    event: Message | CallbackQuery,
    reply: ReplyFunc,
    callback_data: WorksMenu | None = None,
):
    text = (
        "<b>Твои работы</b>\n\n"
        "Посмотри результаты своих последних работ, "
        "а также последних контрольных и самостоятельных."
    )
    edit: bool = callback_data.do_edit if callback_data else False
    await reply(text=text, markup=personal_works_menu(), do_edit=edit)


@router.callback_query(WorksPag.filter(~F.is_class))
async def cb_personal_works(
    callback: CallbackQuery,
    callback_data: WorksPag,
    state: FSMContext,
    db: Connection,
    reply: ReplyFunc,
):
    detail = "кр/ср" if callback_data.is_controls else "работы"

    rendered: tuple[str, InlineKeyboardMarkup] | None = await get_personal_works_page(
        tg_id=callback.from_user.id,
        db=db,
        state=state,
        page=callback_data.page,
        force_reload=callback_data.force_reload,
        is_controls=callback_data.is_controls,
    )
    if rendered is None:
        await callback.answer(f"Твои {detail} пока не найдены", show_alert=True)
        return

    text, keyboard = rendered
    await reply(text, markup=keyboard, do_edit=callback_data.do_edit)


@router.message(Command("class_works"))
@router.callback_query(WorksMenu.filter(F.is_class))
async def cmd_class_works_menu(
    event: Message | CallbackQuery,
    state: FSMContext,
    reply: ReplyFunc,
    callback_data: WorksMenu | None = None,
):
    text = (
        "<b>Работы класса</b>\n\n"
        "Посмотри результаты последних работ класса, "
        "а также последних контрольных и самостоятельных."
    )
    edit: bool = callback_data.do_edit if callback_data else False
    await reply(text=text, markup=class_works_menu(), do_edit=edit)


@router.callback_query(WorksPag.filter(F.is_class))
async def cb_class_works(
    callback: CallbackQuery,
    callback_data: WorksPag,
    state: FSMContext,
    db: Connection,
    reply: ReplyFunc,
):
    detail = "Кр/ср" if callback_data.is_controls else "Работы"

    rendered: list[str, InlineKeyboardMarkup] = await get_class_works_page(
        db=db,
        state=state,
        page=callback_data.page,
        force_reload=callback_data.force_reload,
        is_controls=callback_data.is_controls,
    )
    if rendered is None:
        await callback.answer(f"{detail} класса пока не найдены", show_alert=True)
        return

    text, keyboard = rendered
    await reply(text, markup=keyboard)

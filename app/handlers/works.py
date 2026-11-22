from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiosqlite import Connection

from app.callbacks.works_pag import ClassWorksPag, PersonalWorksPag
from app.keyboards.works import class_works_menu, main_works_menu, personal_works_menu
from app.middlewares.smart_reply import ReplyFunc
from app.texts.works import get_class_works_page, get_personal_works_page

router = Router()


@router.message(Command("works"), StateFilter(None))
@router.callback_query(F.data == "works_menu", StateFilter(None))
async def cmd_works_menu(event: Message | CallbackQuery, reply: ReplyFunc):
    text = (
        "<b>Работы</b>\n\n"
        "Здесь можно посмотреть свои работы и работы класса.\n\n"
        "Выбирай нужный раздел."
    )
    await reply(text=text, markup=main_works_menu())


@router.message(Command("my_works"), StateFilter(None))
@router.callback_query(F.data.startswith("personal_works_menu"), StateFilter(None))
async def cmd_personal_works_menu(event: Message | CallbackQuery, reply: ReplyFunc):
    text = (
        "<b>Твои работы</b>\n\n"
        "Посмотри результаты своих последних работ, "
        "а также последних контрольных и самостоятельных."
    )
    edit = True
    if isinstance(event, CallbackQuery):
        data: list[str] = event.data.split(":")
        edit: bool = len(data) > 1 and data[1] == "edit"

    await reply(text=text, markup=personal_works_menu(), edit=edit)


@router.callback_query(PersonalWorksPag.filter(), StateFilter(None))
async def cb_personal_works(
    callback: CallbackQuery,
    callback_data: PersonalWorksPag,
    state: FSMContext,
    db: Connection,
):
    if not isinstance(callback.message, Message):
        await callback.answer()
        return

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
        await callback.answer(
            f"Твои {detail} пока не найдены",
            show_alert=True,
        )
        return

    text, keyboard = rendered
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.message(Command("class_works"), StateFilter(None))
@router.callback_query(F.data.startswith("class_works_menu"), StateFilter(None))
async def cmd_class_works_menu(event: Message | CallbackQuery, reply: ReplyFunc):
    text = (
        "<b>Работы класса</b>\n\n"
        "Посмотри результаты последних работ класса, "
        "а также последних контрольных и самостоятельных."
    )
    edit = True
    if isinstance(event, CallbackQuery):
        data: list[str] = event.data.split(":")
        edit: bool = len(data) > 1 and data[1] == "edit"

    await reply(text=text, markup=class_works_menu(), edit=edit)


@router.callback_query(ClassWorksPag.filter(), StateFilter(None))
async def cb_class_works(
    callback: CallbackQuery,
    callback_data: ClassWorksPag,
    state: FSMContext,
    db: Connection,
):
    if not isinstance(callback.message, Message):
        await callback.answer()
        return

    detail = "Кр/ср" if callback_data.is_controls else "Работы"

    rendered: list[str, InlineKeyboardMarkup] = await get_class_works_page(
        db=db,
        state=state,
        page=callback_data.page,
        force_reload=callback_data.force_reload,
        is_controls=callback_data.is_controls,
    )
    if rendered is None:
        await callback.answer(
            f"{detail} класса пока не найдены",
            show_alert=True,
        )
        return

    text, keyboard = rendered
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

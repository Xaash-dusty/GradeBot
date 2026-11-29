import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiosqlite import Connection, Row

from app.callbacks.marks import ClassMarksPag, MarksMenu, PersonalMarksView
from app.database.school.marks import get_user_marks
from app.keyboards.marks import (
    class_marks_menu,
    main_marks_menu,
    personal_all_marks_kb,
    personal_marks_menu,
)
from app.middlewares.smart_reply import ReplyFunc
from app.texts.class_marks import get_class_marks_page
from app.texts.personal_marks import get_personal_marks_info, get_personal_marks_table

router = Router()
logger = logging.getLogger(__name__)


@router.message(Command("marks"))
@router.callback_query(F.data == "marks_menu")
async def cmd_marks_menu(
    event: Message | CallbackQuery, state: FSMContext, reply: ReplyFunc
):
    text = (
        "<b>Оценки</b>\n\n"
        "Здесь ты можешь посмотреть свои оценки или узнать, как дела у класса.\n\n"
        "Выбирай нужный раздел."
    )

    await reply(text=text, markup=main_marks_menu())


@router.message(Command("my_marks"))
@router.callback_query(MarksMenu.filter(~F.is_class))
async def cmd_personal_marks_menu(
    event: Message | CallbackQuery,
    reply: ReplyFunc,
    callback_data: MarksMenu | None = None,
):
    text = (
        "<b>Твои оценки</b>\n\n"
        "Посмотри все свои оценки, выбери отдельный предмет "
        "или открой сводку со средними и итоговыми оценками."
    )

    edit: bool = callback_data.do_edit if callback_data else False
    await reply(text=text, markup=personal_marks_menu(), do_edit=edit)


@router.callback_query(PersonalMarksView.filter(~F.is_final))
async def cb_personal_marks(
    callback: CallbackQuery,
    callback_data: PersonalMarksView,
    db: Connection,
    reply: ReplyFunc,
):
    rows: list[Row] = await get_user_marks(db=db, tg_id=callback.from_user.id)

    if not rows:
        await callback.answer("Оценки не найдены", show_alert=True)
        logger.warning(
            "Пользователь не смог получить свои оценки\n"
            f"ID: {callback.from_user.id} | User: {callback.from_user.username} | Name: {callback.from_user.first_name}"
        )
        return

    if not callback_data.is_table:
        text: str = get_personal_marks_info(rows)
    else:
        text: str = get_personal_marks_table(rows)

    await reply(text, markup=personal_all_marks_kb(is_table=not callback_data.is_table))


@router.message(Command("class_marks"))
@router.callback_query(MarksMenu.filter(F.is_class))
async def cmd_class_marks_menu(
    event: Message | CallbackQuery,
    reply: ReplyFunc,
    callback_data: MarksMenu | None = None,
):
    text = (
        "<b>Оценки класса</b>\n\n"
        "Посмотри оценки одноклассников, выбери конкретный предмет "
        "или сравни свои результаты с классом."
    )

    edit: bool = callback_data.do_edit if callback_data else False
    await reply(text=text, markup=class_marks_menu(), do_edit=edit)


@router.callback_query(ClassMarksPag.filter())
async def cb_class_marks_page(
    callback: CallbackQuery,
    callback_data: ClassMarksPag,
    db: Connection,
    state: FSMContext,
    reply: ReplyFunc,
) -> None:
    rendered: tuple[str, InlineKeyboardMarkup] | None = await get_class_marks_page(
        db=db,
        state=state,
        page=callback_data.page,
        force_reload=callback_data.force_reload,
    )
    if rendered is None:
        await callback.answer("Оценки класса пока не найдены", show_alert=True)
        return

    text, keyboard = rendered
    await reply(text, markup=keyboard)

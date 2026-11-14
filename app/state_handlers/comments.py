from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection

from app.database.user_account import leave_comment
from app.keyboards.comment import comment_menu
from app.keyboards.common_kbs import back_kb

router = Router()


class LeaveComment(StatesGroup):
    content = State()


@router.message(Command("comment"), StateFilter(None))
@router.callback_query(F.data == "comment_menu", StateFilter(None))
async def cb_comment_menu(event: Message | CallbackQuery):
    if isinstance(event, Message):
        await event.answer(
            "<b>Меню отзывов</b>Выбери действие", reply_markup=comment_menu()
        )
    else:
        await event.answer()
        await event.message.edit_text(
            "<b>Меню отзывов</b>Выбери действие", reply_markup=comment_menu()
        )


@router.callback_query(F.data == "my_comments")
async def cb_my_comments(callback: CallbackQuery, db: Connection):
    pass


@router.callback_query(F.data == "leave_comment", StateFilter(None))
async def cmd_comment(event: Message | CallbackQuery, state: FSMContext):
    if isinstance(event, Message):
        await event.answer("Какое сообщение ты хочешь написать...\nДля отмены /cancel")
    else:
        await event.answer()
        await event.message.edit_text(
            "Какое сообщение ты хочешь написать...\nДля отмены /cancel"
        )
    await state.set_state(LeaveComment.content)


@router.message(Command("cancel"), StateFilter(LeaveComment))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Отзыв отменен", reply_markup=back_kb(callback="profile"))


@router.message(F.text, LeaveComment.content)
async def leave_comment_content(message: Message, state: FSMContext, db: Connection):
    content: str = message.text.strip()
    if content.startswith("/"):
        await message.answer(
            "В данный момент команды недоступны\nЧтобы отменить отправку отзыва /cancel"
        )
        return

    if len(content) > 50:
        await message.answer(
            "Слишком длинное сообщение. Максимальная длина 50 символов\nДля отмены отзыва /cancel"
        )
        return

    if not await leave_comment(db=db, tg_id=message.from_user.id, content=content):
        await message.answer(
            "Ты уже оствлял точно такой же отзыв. Попробуй написать другое сообщение\n"
            "Для отмены отзыва /cancel"
        )
        return

    await message.answer("Отзыв успешно оставлен. Блародарю за то, что уделил время")
    await state.clear()

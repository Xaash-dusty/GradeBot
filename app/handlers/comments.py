from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection

from app.database.users.comments import leave_comment
from app.keyboards.common import back_kb
from app.states.comments import LeaveCommentState

router = Router()


@router.message(Command("comment"), StateFilter(None))
@router.callback_query(F.data == "comment", StateFilter(None))
async def cmd_comment(event: Message | CallbackQuery, state: FSMContext):
    if isinstance(event, Message):
        await event.answer("Какое сообщение ты хочешь написать...\nДля отмены /cancel")
    else:
        await event.answer()
        await event.message.edit_text(
            "Какое сообщение ты хочешь написать...\nДля отмены /cancel"
        )
    await state.set_state(LeaveCommentState.content)


@router.message(Command("cancel"), StateFilter(LeaveCommentState))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Отзыв отменен", reply_markup=back_kb(callback="profile"))


@router.message(F.text, LeaveCommentState.content)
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

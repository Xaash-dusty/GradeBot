from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from app.database.users.comments import (
    delete_own_comment,
    get_comments,
    has_user_comments,
    leave_comment,
)
from app.keyboards.comment import comment_delete_kb, comment_menu
from app.keyboards.common import back_kb
from app.middlewares.smart_reply import ReplyFunc
from app.states.comments import LeaveCommentState, OwnCommentDeleteState

router = Router()


@router.message(Command("comment"), StateFilter(None))
@router.callback_query(F.data == "comment_menu", StateFilter(None))
async def cmd_comment_menu(event: Message | CallbackQuery, reply: ReplyFunc):
    await reply(
        text=(
            "<b>Отзывы</b>\n\nТы можешь оставить свои отзывы и пожелания,"
            " а также удалить свои оставленные отзывы"
        ),
        markup=comment_menu(),
    )


@router.callback_query(F.data == "my_comments", StateFilter(None))
async def cb_my_comments(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_comments(db=db, tg_id=callback.from_user.id)

    if not rows:
        await callback.answer("Ты не оставлял отзывов")
        return

    blocks: list[str] = ["<b>Отзывы</b>"]

    for r in rows:
        blocks.append(
            f"Отзыв №<b>{r['id']}</b>\nДата отзыва: {r['date']}\n"
            f"Содержание:<blockquote>{r['content']}</blockquote>"
        )

    await callback.answer()
    await callback.message.edit_text(
        "\n\n".join(blocks), reply_markup=comment_delete_kb()
    )


@router.callback_query(F.data == "leave_comment", StateFilter(None))
async def cb_leave_comment(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer(
        "Какое сообщение ты хочешь написать...\nДля отмены введи /cancel"
    )
    await state.set_state(LeaveCommentState.content)


@router.callback_query(F.data == "delete_comment", StateFilter(None))
async def cb_delete_comment(callback: CallbackQuery, state: FSMContext, db: Connection):
    if not await has_user_comments(db=db, tg_id=callback.from_user.id):
        await callback.answer("Ты не оставил ни 1 отзыва")
        return

    await callback.answer()
    await callback.message.answer(
        "Введи номер своего отзыва, которое ты хочешь удалить\nДля отмены введи /cancel"
    )
    await state.set_state(OwnCommentDeleteState.comment_id)


@router.message(
    Command("cancel"), StateFilter(LeaveCommentState, OwnCommentDeleteState)
)
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Отзыв отменен", reply_markup=back_kb(callback="comment_menu"))


@router.message(F.text, LeaveCommentState.content)
async def leave_comment_content(message: Message, state: FSMContext, db: Connection):
    content: str = message.text.strip()
    if content.startswith("/"):
        await message.answer(
            "В данный момент команды недоступны\nЧтобы отменить отправку отзыва введи /cancel"
        )
        return

    # Стоит ли выносить число в env переменные, чтобы можно было изменять вне кода. Сейчас это хардкодинг
    formatted: str = " ".join(content.split())
    if len(formatted) > 250:
        await message.answer(
            "Слишком длинное сообщение. Максимальная длина 250 символов. "
            f"Длина твоего сообщения {len(formatted)}. Попробуй сократить отзыв."
            "\nЧтобы отменить отправку отзыва введи /cancel"
        )
        return

    if not await leave_comment(db=db, tg_id=message.from_user.id, content=formatted):
        await message.answer(
            "Ты уже оставлял точно такой же отзыв. Попробуй написать другое сообщение\n"
            "Для отмены отзыва введи /cancel"
        )
        return

    await message.answer(
        "Отзыв успешно оставлен. Блародарю за то, что уделил время и оставил отзыв",
        reply_markup=back_kb(callback="home"),
    )
    await state.clear()


@router.message(F.text, OwnCommentDeleteState.comment_id)
async def comment_delete_comment_id(
    message: Message, state: FSMContext, db: Connection
):
    comment_id: str = message.text.strip()

    if not comment_id.isdigit():
        await message.answer(
            "Введи число или отмени отправку.\nДля отмены введи /cancel"
        )
        return

    row: Row | None = await delete_own_comment(
        db=db, comment_id=int(comment_id), tg_id=message.from_user.id
    )

    if row is None:
        await message.answer(
            "Не удалось удалить отзыв: возможно ты указал неправильный номер, попробуй еще раз или отмени /cancel"
        )
        return

    await message.answer(
        "<b>Отзывы</b>\n\nОтзыв удален\n"
        f"Дата добавления: {row['date']}\nСодержание:\n<blockquote>{row['content']}</blockquote>",
        reply_markup=back_kb(callback="comment_menu"),
    )
    await state.clear()

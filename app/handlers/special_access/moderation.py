from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from app.database.exceptions import AlreadyBanError, UserNotBannedError
from app.database.users.accounts import has_user_account
from app.database.users.bans import ban_user, is_banned, unban_user
from app.database.users.comments import delete_any_comment, get_comments
from app.filters.roles import RoleFilter
from app.keyboards.comment import comment_moderation_panel
from app.keyboards.common import back_kb
from app.keyboards.control import moder_panel, retry_ban_kb, retry_unban_kb
from app.middlewares.smart_reply import ReplyFunc
from app.states.comments import AnyCommentDeleteState
from app.states.moderation import BanUserState, UnbanUserState

router = Router()
router.message.filter(RoleFilter(allowed_roles=["admin", "moder"]))
router.callback_query.filter(RoleFilter(allowed_roles=["admin", "moder"]))


@router.message(Command("moder"), StateFilter(None))
@router.callback_query(F.data == "moder_panel", StateFilter(None))
async def cmd_moder(event: Message | CallbackQuery, reply: ReplyFunc):
    await reply(
        text=(
            "<b>Управление</b>\n\nТы можешь управлять аккаунтами пользователей и отзывами, а также "
            "просматривать данные об учениках, пользователях и отзывах\n\n"
            "Выбери действие, которое хочешь сделать или открой панель для просмотра данных."
        ),
        markup=moder_panel(),
    )


@router.callback_query(F.data == "comment_panel", StateFilter(None))
async def cb_comment_panel(callback: CallbackQuery, role: str):
    await callback.answer()
    await callback.message.edit_text(
        "<b>Управление отзывами</b>\n\nУдаляй и просматривай оставленные отзывы сколько угодно.",
        reply_markup=comment_moderation_panel(role),
    )


@router.callback_query(F.data == "comment_moder_delete", StateFilter(None))
async def cb_comment_delete(callback: CallbackQuery, state: FSMContext, db: Connection):
    if not await get_comments(db=db):
        await callback.answer("Отзывов не нашлось")
        return

    await state.set_state(AnyCommentDeleteState.comment_id)
    await callback.answer()
    await callback.message.answer(
        "<b>Управление отзывами</b>\n\nОжидание id отзыва\nДля отмены /cancel"
    )


@router.callback_query(F.data == "ban", StateFilter(None))
async def cb_ban(callback: CallbackQuery, state: FSMContext):
    await state.set_state(BanUserState.tg_id)
    await callback.answer()
    await callback.message.answer(
        "<b>Управление</b>\n\nОжидание телеграм id\nДля отмены /cancel"
    )


@router.callback_query(F.data == "unban", StateFilter(None))
async def cb_unban(callback: CallbackQuery, state: FSMContext):
    await state.set_state(UnbanUserState.tg_id)
    await callback.answer()
    await callback.message.answer(
        "<b>Управление</b>\n\nОжидание телеграм id\nДля отмены /cancel"
    )


@router.message(
    Command("cancel"), StateFilter(BanUserState, UnbanUserState, AnyCommentDeleteState)
)
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "<b>Управление</b>\n\nФорма отменена",
        reply_markup=back_kb(callback="admin_panel"),
    )


@router.message(F.text, AnyCommentDeleteState.comment_id)
async def comment_delete_comment_id(
    message: Message, state: FSMContext, role: str, db: Connection
):
    comment_id: str = message.text.strip()

    if not comment_id.isdigit():
        await message.answer("<b>Управление</b>\n\nВведи число или отмени /cancel")
        return

    row: Row | None = await delete_any_comment(db=db, comment_id=int(comment_id))

    if row is None:
        await message.answer(
            "Не удалось удалить отзыв: возможно ты указал некорректный id, попробуй еще раз или отмени /cancel"
        )
        return

    await message.answer(
        "<b>Управление</b>\n\n<b>Отзыв удален</b>\n\n"
        f"Tg ID: {row['tg_id']}\nContent:<blockquote>{row['content']}</blockquote>\nDate: {row['date']}",
        reply_markup=comment_moderation_panel(role),
    )
    await state.clear()


@router.message(F.text, BanUserState.tg_id)
async def ban_tg_id(message: Message, state: FSMContext, db: Connection):
    tg_id: str = message.text.strip()

    if not tg_id.isdigit():
        await message.answer("<b>Управление</b>\n\nВведи число\nДля отмены /cancel")
        return

    if not await has_user_account(db=db, tg_id=int(tg_id)):
        await message.answer(
            "<b>Управление</b>\n\n"
            "Такого пользователя не существует или у него нет аккаунта в боте\n"
            "Попробуй ввести другой id или отмени форму /cancel"
        )
        return

    if await is_banned(db=db, tg_id=int(tg_id)):
        await message.answer(
            "<b>Управление</b>\n\nПользователь уже забанен, попробуй ввести другой id"
        )
        return

    await state.update_data(tg_id=int(tg_id))
    await state.set_state(BanUserState.cause)
    await message.answer("<b>Управление</b>\n\nОжидание причины\nДля отмены /cancel")


@router.message(F.text, BanUserState.cause)
async def ban_cause(message: Message, state: FSMContext, db: Connection):
    data: dict = await state.get_data()
    tg_id: int = data["tg_id"]
    cause: str = message.text.strip()

    try:
        ban_info: Row = await ban_user(db=db, tg_id=tg_id, cause=cause)
    except AlreadyBanError:
        await message.answer(
            "<b>Управление</b>\n\nНе удалось забанить пользователя: пользователь уже в бане",
            reply_markup=retry_ban_kb(),
        )
    else:
        real_cause: str = ban_info["cause"]
        date: str = ban_info["ban_date"]

        await message.answer(
            f"<b>Управление</b>\n\nПользователь забанен\nID: {tg_id}\nCause: {real_cause}\nDate: {date}",
            reply_markup=back_kb(callback="admin_panel"),
        )
    finally:
        await state.clear()


@router.message(F.text, UnbanUserState.tg_id)
async def unban_tg_id(message: Message, state: FSMContext, db: Connection):
    tg_id: str = message.text.strip()

    if not tg_id.isdigit():
        await message.answer("<b>Управление</b>\n\nВведи число\nДля отмены /cancel")
        return

    if not await has_user_account(db=db, tg_id=int(tg_id)):
        await message.answer(
            "<b>Управление</b>\n\n"
            "Такого пользователя не существует или у него нет аккаунта в боте\n"
            "Попробуй ввести другой id или отмени форму /cancel"
        )
        return

    try:
        ban_info: Row = await unban_user(db=db, tg_id=int(tg_id))
    except UserNotBannedError:
        await message.answer(
            "<b>Управление</b>\n\nНе удалось разбанить пользователя: он итак не забанен",
            reply_markup=retry_unban_kb(),
        )
    else:
        cause: str = ban_info["cause"]
        date: str = ban_info["ban_date"]

        await message.answer(
            f"<b>Управление</b>\n\nПользователь успешно разбанен\nID: {tg_id}\nCause: {cause}\nBan date: {date}",
            reply_markup=back_kb(callback="admin_panel"),
        )
    finally:
        await state.clear()

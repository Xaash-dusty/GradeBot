from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection

from app.database.exceptions import AlreadyBanError, UserNotBannedError
from app.database.user_account import ban_user, has_account, is_banned, unban_user
from app.filters.roles_filter import RoleFilter
from app.keyboards.common_kbs import back_kb
from app.keyboards.control_kbs import retry_ban_kb, retry_unban_kb

router = Router()
router.message.filter(RoleFilter(allowed_roles=["admin", "moder"]))
router.callback_query.filter(RoleFilter(allowed_roles=["admin", "moder"]))


class BanUserState(StatesGroup):
    tg_id = State()
    cause = State()


class UnbanUserState(StatesGroup):
    tg_id = State()


@router.callback_query(F.data == "ban", StateFilter(None))
async def cb_ban(callback: CallbackQuery, state: FSMContext):
    await state.set_state(BanUserState.tg_id)
    await callback.answer()
    await callback.message.answer(
        "<b>Модер панель</b>\n\nОжидание телеграм id\nДля отмены /cancel"
    )


@router.callback_query(F.data == "unban", StateFilter(None))
async def cb_unban(callback: CallbackQuery, state: FSMContext):
    await state.set_state(UnbanUserState.tg_id)
    await callback.answer()
    await callback.message.answer(
        "<b>Модер панель</b>\n\nОжидание телеграм id\nДля отмены /cancel"
    )


@router.message(Command("cancel"), StateFilter(BanUserState, UnbanUserState))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "<b>Модер панель</b>\n\nФорма отменена",
        reply_markup=back_kb(callback="admin_panel"),
    )


@router.message(F.text, BanUserState.tg_id)
async def ban_tg_id(message: Message, state: FSMContext, db: Connection):
    if not await has_account(db=db, tg_id=message.text.strip()):
        await message.answer(
            "<b>Модер панель</b>\n\n"
            "Такого пользователя не существует или у него нет аккаунта в боте\n"
            "Попробуй ввести другой id или отмени форму /cancel"
        )
        return

    if await is_banned(db=db, tg_id=message.text.strip()):
        await message.answer(
            "<b>Модер панель</b>\n\nПользователь уже забанен, попробуй ввести другой id"
        )
        return

    await state.update_data(tg_id=message.text.strip())
    await state.set_state(BanUserState.cause)
    await message.answer("<b>Модер панель</b>\n\nОжидание причины\nДля отмены /cancel")


@router.message(F.text, BanUserState.cause)
async def ban_cause(message: Message, state: FSMContext, db: Connection):
    data: dict = await state.get_data()
    tg_id: int = data["tg_id"]
    cause: str = message.text.strip()

    try:
        ban_info: dict[str, str] = await ban_user(db=db, tg_id=tg_id, cause=cause)
    except AlreadyBanError:
        await message.answer(
            "<b>Модер панель</b>\n\nНе удалось забанить пользователя: пользователь уже в бане",
            reply_markup=retry_ban_kb(),
        )
    else:
        real_cause: str = ban_info["cause"]
        date: str = ban_info["ban_date"]

        await message.answer(
            f"<b>Модер панель</b>\n\nПользователь забанен\nID: {tg_id}\nCause: {real_cause}\nDate: {date}",
            reply_markup=back_kb(callback="admin_panel"),
        )
    finally:
        await state.clear()


@router.message(F.text, UnbanUserState.tg_id)
async def unban_tg_id(message: Message, state: FSMContext, db: Connection):
    tg_id = message.text.strip()

    if not await has_account(db=db, tg_id=message.text.strip()):
        await message.answer(
            "<b>Модер панель</b>\n\n"
            "Такого пользователя не существует или у него нет аккаунта в боте\n"
            "Попробуй ввести другой id или отмени форму /cancel"
        )
        return

    try:
        ban_info: dict[str, str] = await unban_user(db=db, tg_id=tg_id)
    except UserNotBannedError:
        await message.answer(
            "<b>Модер панель</b>\n\nНе удалось разбанить пользователя: он итак не забанен",
            reply_markup=retry_unban_kb(),
        )
    else:
        cause: str = ban_info["cause"]
        date: str = ban_info["ban_date"]

        await message.answer(
            f"<b>Модер панель</b>\n\nПользователь успешно разбанен\nID: {tg_id}\nCause: {cause}\nBan date: {date}",
            reply_markup=back_kb(callback="admin_panel"),
        )
    finally:
        await state.clear()

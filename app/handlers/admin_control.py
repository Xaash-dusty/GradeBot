import sys

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection

from app.database.admin_db import (
    change_role,
    get_password_by_person_id,
)
from app.database.exceptions import UnknownRoleIdError, UnknownTelegramIdError
from app.database.get_school_data import is_person_exists
from app.database.user_account import has_account
from app.filters.roles_filter import RoleFilter
from app.keyboards.common_kbs import back_kb
from app.keyboards.control_kbs import (
    admin_panel,
    retry_change_role_kb,
)

router = Router()
router.message.filter(RoleFilter(allowed_roles=["admin"]))
router.callback_query.filter(RoleFilter(allowed_roles=["admin"]))


class SettingNewRole(StatesGroup):
    tg_id = State()
    role = State()


class ReceivingPassword(StatesGroup):
    person_id = State()


@router.message(Command("admin"), StateFilter(None))
@router.callback_query(F.data == "admin_panel", StateFilter(None))
async def cmd_admin(event: Message | CallbackQuery):
    if isinstance(event, Message):
        await event.answer(
            "<b>Админ панель</b>\n\nВыбери действие ниже", reply_markup=admin_panel()
        )
    else:
        await event.answer()
        await event.message.edit_text(
            "<b>Админ панель</b>\n\nВыбери действие ниже", reply_markup=admin_panel()
        )


@router.callback_query(F.data == "set_role", StateFilter(None))
async def cb_set_role(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SettingNewRole.tg_id)
    await callback.answer()
    await callback.message.answer(
        "<b>Админ панель</b>\n\nОжидание телеграм id\nДля отмены /cancel"
    )


@router.callback_query(F.data == "get_password", StateFilter(None))
async def cb_get_password(callback: CallbackQuery, state: FSMContext):
    await state.set_state(ReceivingPassword.person_id)
    await callback.answer()
    await callback.message.answer(
        "<b>Админ панель</b>\n\nОжидание id ученика\nДля отмены /cancel"
    )


@router.message(Command("stop"))
@router.callback_query(F.data == "stop_bot")
async def cb_stop_bot(event: CallbackQuery):
    if isinstance(event, Message):
        await event.answer("<b>Админ панель</b>\n\nБот остановлен")
    else:
        await event.answer()
        await event.message.answer("<b>Админ панель</b>\n\nБот остановлен")
    sys.exit(0)


@router.message(Command("cancel"), StateFilter(SettingNewRole, ReceivingPassword))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "<b>Админ панель</b>\n\nФорма отменена",
        reply_markup=back_kb(callback="admin_panel"),
    )


@router.message(F.text, SettingNewRole.tg_id)
async def role_setting_tg_id(message: Message, state: FSMContext, db: Connection):
    if not message.text.isdigit():
        await message.answer("<b>Админ панель</b>\n\nВведи число\nДля отмены /cancel")
        return

    tg_id: int = message.text.strip()

    if not await has_account(db=db, tg_id=tg_id):
        await message.answer(
            "<b>Админ панель</b>\n\n"
            "Такого пользователя не существует или у него нет аккаунта в боте\n"
            "Попробуй ввести другой id или отмени форму /cancel"
        )
        return

    await state.update_data(tg_id=tg_id)
    await state.set_state(SettingNewRole.role)
    await message.answer("<b>Админ панель</b>\n\nОжидание роли\nДля отмены /cancel")


@router.message(F.text, SettingNewRole.role)
async def role_setting_role(message: Message, state: FSMContext, db: Connection):
    data: dict = await state.get_data()
    tg_id: int = data["tg_id"]
    new_role: str = message.text.strip().lower()

    try:
        await change_role(db=db, tg_id=tg_id, new_role=new_role)
    except UnknownTelegramIdError:
        await message.answer(
            "<b>Админ панель</b>\n\nПользователь не найден, форма отменена",
            reply_markup=retry_change_role_kb(),
        )
        await state.clear()
    except UnknownRoleIdError:
        await message.answer(
            "<b>Админ панель</b>\n\nРоль не найдена, попробуй ввести роль снова или отмени форму /cancel"
        )
    else:
        await message.answer(
            f"<b>Админ панель</b>\n\nРоль изменена\nId: {tg_id}\nNew role: {new_role}",
            reply_markup=back_kb(callback="admin_panel"),
        )
        await state.clear()


@router.message(F.text, ReceivingPassword.person_id)
async def receiving_password_person_id(
    message: Message, state: FSMContext, db: Connection
):
    if not message.text.isdigit():
        await message.answer("<b>Админ панель</b>\n\nВведи число\nДля отмены /cancel")
        return

    person_id = int(message.text.strip())

    if not await is_person_exists(db=db, person_id=person_id):
        await message.answer(
            "<b>Админ панель</b>\n\nТакого ученика нет\nПопробуй еще раз или отмени /cancel"
        )
        return

    password: str | None = await get_password_by_person_id(db=db, person_id=person_id)

    await message.answer(password, reply_markup=back_kb(callback="admin_panel"))
    await state.clear()

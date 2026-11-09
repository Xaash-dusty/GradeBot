import sys

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection

from app.database.exceptions import UnknownRoleIdError, UnknownTelegramIdError
from app.database.user_account import change_role
from app.filters.roles_filter import RoleFilter
from app.keyboards.admin_kbs import admin_panel
from app.keyboards.common_kbs import back_kb

router = Router()
router.message.filter(RoleFilter(allowed_roles=["admin"]))
router.callback_query.filter(RoleFilter(allowed_roles=["admin"]))


class SettingNewRole(StatesGroup):
    tg_id = State()
    role = State()


@router.message(Command("cancel"), StateFilter(SettingNewRole))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Форма отменена")


@router.message(SettingNewRole.tg_id)
async def role_setting_tg_id(message: Message, state: FSMContext):
    await state.update_data(tg_id=message.text)
    await state.set_state(SettingNewRole.role)
    await message.answer("Ожидание роли")


@router.message(SettingNewRole.role)
async def role_setting_role(message: Message, state: FSMContext, db: Connection):
    data = await state.get_data()
    tg_id = data["tg_id"]
    new_role = message.text
    
    try:
        await change_role(db=db, tg_id=tg_id, new_role=new_role)
    except UnknownTelegramIdError:
        await message.answer("Пользователь с таким телеграм id не найден")
    except UnknownRoleIdError:
        await message.answer("Роль не найдена")
    else:
        await message.answer("Роль изменена")
    await message.answer("Состояние отчищено", reply_markup=back_kb(callback="admin_panel"))
    await state.clear()


@router.message(Command("admin"), StateFilter(None))
@router.callback_query(F.data == "admin_panel", StateFilter(None))
async def cmd_admin(event: Message | CallbackQuery):
    await event.answer(
        "Админская панель. Выбери действие ниже", reply_markup=admin_panel()
    )


@router.callback_query(F.data == "admin:stop_bot")
async def cb_stop_bot(callback: CallbackQuery):
    await callback.message.answer("Бот остановлен")
    sys.exit(0)


@router.callback_query(F.data == "admin:set_role", StateFilter(None))
async def cb_set_role(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SettingNewRole.tg_id)
    await callback.message.answer("Ожидание телеграм id")


@router.callback_query(F.data == "admin:ban")
async def cb_ban(callback: CallbackQuery):
    pass


@router.callback_query(F.data == "admin:unban")
async def cb_unban(callback: CallbackQuery):
    pass

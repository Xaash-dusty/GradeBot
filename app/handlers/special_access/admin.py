import html

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection

from app.database.exceptions import UnknownRoleIdError, UnknownTelegramIdError
from app.database.school.catalog import person_exists
from app.database.users.accounts import has_user_account
from app.database.users.credentials import get_password_by_person_id
from app.database.users.roles import change_role
from app.filters.roles import RoleFilter
from app.keyboards.control import (
    admin_panel,
    retry_change_role_kb,
)
from app.keyboards.general import back_kb
from app.middlewares.smart_reply import ReplyFunc
from app.states.admin import ReceivingPasswordState, SettingNewRoleState

router = Router()
router.message.filter(RoleFilter(allowed_roles=["admin"]))
router.callback_query.filter(RoleFilter(allowed_roles=["admin"]))


@router.message(Command("admin"))
@router.callback_query(F.data == "admin_panel")
async def cmd_admin(event: Message | CallbackQuery, reply: ReplyFunc):
    await reply(
        text=(
            "<b>Управление</b>\n\nТы можешь управлять аккаунтами пользователей и отзывами, а также "
            "просматривать данные об учениках, пользователях и отзывах\n\n"
            "Выбери действие, которое хочешь сделать или открой панель для просмотра данных."
        ),
        markup=admin_panel(),
    )


@router.callback_query(F.data == "set_role", StateFilter(None))
async def cb_set_role(callback: CallbackQuery, state: FSMContext, reply: ReplyFunc):
    await reply(
        "<b>Управление</b>\n\nОжидание телеграм id\nДля отмены /cancel", do_edit=False
    )
    await state.set_state(SettingNewRoleState.tg_id)


@router.callback_query(F.data == "get_password", StateFilter(None))
async def cb_get_password(callback: CallbackQuery, state: FSMContext, reply: ReplyFunc):
    await reply(
        "<b>Управление</b>\n\nОжидание id ученика\nДля отмены /cancel", do_edit=False
    )
    await state.set_state(ReceivingPasswordState.person_id)


@router.message(
    Command("cancel"), StateFilter(SettingNewRoleState, ReceivingPasswordState)
)
async def cmd_cancel(message: Message, reply: ReplyFunc):
    await reply(
        "<b>Управление</b>\n\nФорма отменена",
        markup=back_kb(callback="admin_panel"),
    )


@router.message(F.text, SettingNewRoleState.tg_id)
async def role_setting_tg_id(message: Message, state: FSMContext, db: Connection):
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

    await state.update_data(tg_id=int(tg_id))
    await state.set_state(SettingNewRoleState.role)
    await message.answer("<b>Управление</b>\n\nОжидание роли\nДля отмены /cancel")


@router.message(F.text, SettingNewRoleState.role)
async def role_setting_role(
    message: Message, state: FSMContext, db: Connection, reply: ReplyFunc
):
    data: dict = await state.get_data()
    tg_id: int = data["tg_id"]
    new_role: str = message.text.strip().lower()

    try:
        await change_role(db=db, tg_id=tg_id, new_role=new_role)
    except UnknownTelegramIdError:
        await reply(
            "<b>Управление</b>\n\nПользователь не найден, форма отменена",
            markup=retry_change_role_kb(),
        )
    except UnknownRoleIdError:
        await message.answer(
            "<b>Управление</b>\n\nРоль не найдена, попробуй ввести роль снова или отмени форму /cancel"
        )
    else:
        await reply(
            f"<b>Управление</b>\n\nРоль изменена\nId: {tg_id}\nNew role: {new_role}",
            markup=back_kb(callback="admin_panel"),
        )


@router.message(F.text, ReceivingPasswordState.person_id)
async def receiving_password_person_id(
    message: Message, db: Connection, reply: ReplyFunc
):
    person_id: str = message.text.strip()

    if not person_id.isdigit():
        await message.answer("<b>Управление</b>\n\nВведи число\nДля отмены /cancel")
        return

    if not await person_exists(db=db, person_id=int(person_id)):
        await message.answer(
            "<b>Управление</b>\n\nТакого ученика нет\nПопробуй еще раз или отмени /cancel"
        )
        return

    password: str | None = await get_password_by_person_id(
        db=db, person_id=int(person_id)
    )
    if not password:
        await reply(
            "<b>Управление</b>\n\nПароль для этого ученика не найден",
            markup=back_kb(callback="admin_panel"),
        )
        return

    await reply(
        f"<code>{html.escape(password)}</code>",
        markup=back_kb(callback="admin_panel"),
    )

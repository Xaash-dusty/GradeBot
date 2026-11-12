import html

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection, Row

from app.database.admin_db import (
    ban_user,
    get_ban_list,
    get_comments,
    get_users,
    is_banned,
    unban_user,
)
from app.database.exceptions import (
    AlreadyBanError,
    UserNotBannedError,
)
from app.database.get_school_data import get_persons
from app.database.user_account import has_account
from app.filters.roles_filter import RoleFilter
from app.keyboards.common_kbs import back_kb
from app.keyboards.control_kbs import (
    moder_panel,
    receiving_data_kb,
    retry_ban_kb,
    retry_unban_kb,
)

router = Router()
router.message.filter(RoleFilter(allowed_roles=["admin", "moder"]))
router.callback_query.filter(RoleFilter(allowed_roles=["admin", "moder"]))


class BanUserState(StatesGroup):
    tg_id = State()
    cause = State()


class UnbanUserState(StatesGroup):
    tg_id = State()


@router.message(Command("moder"), StateFilter(None))
@router.callback_query(F.data == "moder_panel", StateFilter(None))
async def cmd_moder(event: Message | CallbackQuery):
    if isinstance(event, Message):
        await event.answer(
            "<b>Модер панель</b>\n\nВыбери действие ниже", reply_markup=moder_panel()
        )
    else:
        await event.answer()
        await event.message.edit_text(
            "<b>Модер панель</b>\n\nВыбери действие ниже", reply_markup=moder_panel()
        )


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
    if not message.text.isdigit():
        await message.answer("<b>Модер панель</b>\n\nВведи число\nДля отмены /cancel")
        return

    tg_id: int = message.text.strip()

    if not await has_account(db=db, tg_id=tg_id):
        await message.answer(
            "<b>Модер панель</b>\n\n"
            "Такого пользователя не существует или у него нет аккаунта в боте\n"
            "Попробуй ввести другой id или отмени форму /cancel"
        )
        return

    if await is_banned(db=db, tg_id=tg_id):
        await message.answer(
            "<b>Модер панель</b>\n\nПользователь уже забанен, попробуй ввести другой id"
        )
        return

    await state.update_data(tg_id=tg_id)
    await state.set_state(BanUserState.cause)
    await message.answer("<b>Модер панель</b>\n\nОжидание причины\nДля отмены /cancel")


@router.message(F.text, BanUserState.cause)
async def ban_cause(message: Message, state: FSMContext, db: Connection):
    data: dict = await state.get_data()
    tg_id: int = data["tg_id"]
    cause: str = message.text.strip()

    try:
        ban_info: Row = await ban_user(db=db, tg_id=tg_id, cause=cause)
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
    if not message.text.isdigit():
        await message.answer("<b>Модер панель</b>\n\nВведи число\nДля отмены /cancel")
        return

    tg_id: int = message.text.strip()

    if not await has_account(db=db, tg_id=tg_id):
        await message.answer(
            "<b>Модер панель</b>\n\n"
            "Такого пользователя не существует или у него нет аккаунта в боте\n"
            "Попробуй ввести другой id или отмени форму /cancel"
        )
        return

    try:
        ban_info: Row = await unban_user(db=db, tg_id=tg_id)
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


@router.callback_query(F.data == "data")
async def cb_data(callback: CallbackQuery, role: str):
    await callback.answer()
    await callback.message.edit_text(
        "<b>Данные</b>\n\nВыбери, что ты хочешь узнать",
        reply_markup=receiving_data_kb(role=role),
    )


@router.callback_query(F.data == "user_list")
async def cb_user_list(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_users(db=db)
    blocks: list[str] = ["<b>Данные. Пользователи</b>"]

    blocks.append(f"Всего пользователей: {len(rows)}")

    for n, r in enumerate(rows, start=1):
        un: str | None = r["username"]
        fn: str = r["first_name"][:10]

        blocks.append(
            f"<b>{n}</b>. ID: <code>{r['tg_id']}</code>\n"
            f"{fn.strip()} ({r['name']}) | {un if un else 'Нет юза'}\n"
            f"Role: <b>{r['role']}</b> | <i>{'Забанен' if r['is_ban'] else 'Не забанен'}</i>\n"
            f"Анонимность <b>{'вкл' if r['is_anon'] else 'выкл'}</b>\n"
            f"Дата создания: {r['creation_date']}\nПоследняя активность {r['last_activity']}"
        )

    await callback.answer()
    await callback.message.edit_text(
        "\n\n".join(blocks), reply_markup=back_kb(callback="data")
    )


@router.callback_query(F.data == "person_list")
async def cb_person_list(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_persons(db=db)
    blocks: list[str] = ["<b>Данные. Ученики</b>\n"]

    blocks.append(f"Всего учеников: {len(rows)}\n")

    for n, r in enumerate(rows, start=1):
        blocks.append(f"<b>{n}</b>. {r['name']} | <code>{r['person_id']}</code>")

    await callback.answer()
    await callback.message.edit_text(
        "\n".join(blocks), reply_markup=back_kb(callback="data")
    )


@router.callback_query(F.data == "ban_list")
async def cb_ban_list(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_ban_list(db=db)

    if not rows:
        await callback.answer(
            "Список банов пуст. Может стоит пополнить?", show_alert=True
        )
        return

    blocks: list[str] = ["<b>Данные. Баны</b>\n"]

    blocks.append(f"Всего банов: {len(rows)}")

    for n, r in enumerate(rows, start=1):
        if r["username"]:
            link = f"@{r['username']}"
        else:
            link = f"<a href='tg://user?id={r['tg_id']}'>{html.escape(r['first_name'][:10])}</a>"

        blocks.append(
            f"<b>{n}</b>. {r['name']} — {link}\nDate: <i>{r['ban_date']}</i>\nCause: {r['cause']}"
        )

    await callback.answer()
    await callback.message.edit_text(
        "\n".join(blocks), reply_markup=back_kb(callback="data")
    )


@router.callback_query(F.data == "comment_list")
async def cb_comment_list(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_comments(db=db)

    if not rows:
        await callback.answer("Отзывов нет")
        return

    blocks: list[str] = ["<b>Данные. Отзывы</b>"]

    blocks.append(f"Всего отзывов: {len(rows)}")

    for r in rows:
        blocks.append(
            f"<b>{r['id']}</b>. ID: <code>{r['tg_id']}</code>\nDate: {r['date']}\n{r['content']}"
        )

    await callback.answer()
    await callback.message.edit_text(
        "\n\n".join(blocks), reply_markup=back_kb(callback="data")
    )

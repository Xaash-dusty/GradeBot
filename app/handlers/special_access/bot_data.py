import html

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.types import CallbackQuery
from aiosqlite import Connection, Row

from app.database.school.catalog import get_persons
from app.database.users.accounts import get_users
from app.database.users.bans import get_ban_list
from app.database.users.comments import get_comments
from app.filters.roles import RoleFilter
from app.keyboards.comment import comment_list_kb
from app.keyboards.common import back_kb
from app.keyboards.control import receiving_data_kb

router = Router()
router.message.filter(RoleFilter(allowed_roles=["admin", "moder"]))
router.callback_query.filter(RoleFilter(allowed_roles=["admin", "moder"]))


@router.callback_query(F.data == "data", StateFilter(None))
async def cb_data(callback: CallbackQuery, role: str):
    await callback.answer()
    await callback.message.edit_text(
        "<b>Данные</b>\n\nЗдесь представлена вся доступная тебе информация\n\nВыбирай нужный раздел.",
        reply_markup=receiving_data_kb(role=role),
    )


@router.callback_query(F.data == "user_list", StateFilter(None))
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


@router.callback_query(F.data == "person_list", StateFilter(None))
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


@router.callback_query(F.data == "ban_list", StateFilter(None))
async def cb_ban_list(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_ban_list(db=db)

    if not rows:
        await callback.answer("Список банов пуст. Может стоит пополнить?")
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


@router.callback_query(F.data == "comment_list", StateFilter(None))
async def cb_comment_list(callback: CallbackQuery, db: Connection):
    rows: list[Row] = await get_comments(db=db)

    if not rows:
        await callback.answer("Отзывов нет")
        return

    blocks: list[str] = ["<b>Данные. Отзывы</b>"]

    blocks.append(f"Всего отзывов: {len(rows)}")

    for r in rows:
        blocks.append(
            f"ID: <b>{r['id']}</b>\nTg ID: <code>{r['tg_id']}</code>\n"
            f"Date: {r['date']}<blockquote>{r['content']}</blockquote>"
        )

    await callback.answer()
    await callback.message.edit_text(
        "\n\n".join(blocks), reply_markup=comment_list_kb()
    )

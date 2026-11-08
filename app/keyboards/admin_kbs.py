from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def admin_panel():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(text="Забанить пользователя", callback_data="admin:ban")
    )
    builder.add(
        InlineKeyboardButton(text="Разбанить пользователя", callback_data="admin:unban")
    )
    builder.add(
        InlineKeyboardButton(text="Установить роль", callback_data="admin:set_role")
    )
    builder.add(
        InlineKeyboardButton(text="Остановить бота", callback_data="admin:stop_bot")
    )
    builder.add(InlineKeyboardButton(text="Данные", callback_data="admin:data"))

    builder.adjust(1)
    return builder.as_markup()


def admin_data():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(text="Список ролей", callback_data="admin:role_list")
    )
    builder.add(
        InlineKeyboardButton(text="Список банов", callback_data="admin:ban_list")
    )
    builder.add(
        InlineKeyboardButton(text="Список паролей", callback_data="admin:password_list")
    )
    builder.add(
        InlineKeyboardButton(
            text="Список пользователей", callback_data="admin:user_list"
        )
    )
    builder.add(InlineKeyboardButton(text="Назад", callback_data="admin_panel"))

    builder.adjust(1)
    return builder.as_markup()

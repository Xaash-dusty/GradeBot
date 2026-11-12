from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def admin_panel():
    builder = InlineKeyboardBuilder()

    builder.add(InlineKeyboardButton(text="Забанить пользователя", callback_data="ban"))
    builder.add(
        InlineKeyboardButton(text="Разбанить пользователя", callback_data="unban")
    )
    builder.add(InlineKeyboardButton(text="Установить роль", callback_data="set_role"))
    builder.add(InlineKeyboardButton(text="Остановить бота", callback_data="stop_bot"))
    builder.add(InlineKeyboardButton(text="Данные", callback_data="data"))

    builder.adjust(1)
    return builder.as_markup()


def admin_data():
    builder = InlineKeyboardBuilder()

    builder.add(InlineKeyboardButton(text="Список банов", callback_data="ban_list"))
    builder.add(
        InlineKeyboardButton(text="Список паролей", callback_data="password_list")
    )
    builder.add(
        InlineKeyboardButton(text="Список пользователей", callback_data="user_list")
    )
    builder.add(InlineKeyboardButton(text="Назад", callback_data="admin_panel"))

    builder.adjust(1)
    return builder.as_markup()


def retry_change_role_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(text="Попробовать снова", callback_data="set_role")
    )
    builder.add(InlineKeyboardButton(text="Назад", callback_data="admin_panel"))

    builder.adjust(1)
    return builder.as_markup()


def retry_ban_kb():
    builder = InlineKeyboardBuilder()
    
    builder.add(
        InlineKeyboardButton(text="Попробовать снова", callback_data="ban")
    )
    builder.add(InlineKeyboardButton(text="Назад", callback_data="admin_panel"))

    builder.adjust(1)
    return builder.as_markup()


def retry_unban_kb():
    builder = InlineKeyboardBuilder()

    builder.add(InlineKeyboardButton(text="Попробовать снова", callback_data="unban"))
    builder.add(InlineKeyboardButton(text="Назад", callback_data="admin_panel"))

    builder.adjust(1)
    return builder.as_markup()
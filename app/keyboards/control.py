from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def admin_panel():
    builder = InlineKeyboardBuilder()

    builder.add(InlineKeyboardButton(text="Забанить пользователя", callback_data="ban"))
    builder.add(
        InlineKeyboardButton(text="Разбанить пользователя", callback_data="unban")
    )
    builder.add(InlineKeyboardButton(text="Установить роль", callback_data="set_role"))
    builder.add(
        InlineKeyboardButton(text="Получить пароль", callback_data="get_password")
    )
    builder.add(InlineKeyboardButton(text="Остановить бота", callback_data="stop_bot"))
    builder.add(
        InlineKeyboardButton(text="Управление отзывами", callback_data="comment_panel")
    )
    builder.add(InlineKeyboardButton(text="Данные", callback_data="data"))

    builder.adjust(2)
    return builder.as_markup()



def moder_panel():
    builder = InlineKeyboardBuilder()

    builder.add(InlineKeyboardButton(text="Забанить пользователя", callback_data="ban"))
    builder.add(
        InlineKeyboardButton(text="Разбанить пользователя", callback_data="unban")
    )
    builder.add(
        InlineKeyboardButton(text="Управление отзывами", callback_data="comment_panel")
    )
    builder.add(InlineKeyboardButton(text="Данные", callback_data="data"))

    builder.adjust(1)
    return builder.as_markup()


def receiving_data_kb(role: str):
    builder = InlineKeyboardBuilder()

    builder.add(InlineKeyboardButton(text="Пользователи", callback_data="user_list"))
    builder.add(InlineKeyboardButton(text="Ученики", callback_data="person_list"))
    builder.add(InlineKeyboardButton(text="Баны", callback_data="ban_list"))
    builder.add(InlineKeyboardButton(text="Отзывы", callback_data="comment_list"))
    builder.add(
        InlineKeyboardButton(
            text="Панель управления",
            callback_data=f"{'admin' if role == 'admin' else 'moder'}_panel",
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def retry_change_role_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(text="Попробовать снова", callback_data="set_role")
    )
    builder.add(
        InlineKeyboardButton(
            text="Панель управления",
            callback_data="admin_panel",
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def retry_ban_kb(role: str):
    builder = InlineKeyboardBuilder()

    builder.add(InlineKeyboardButton(text="Попробовать снова", callback_data="ban"))
    builder.add(
        InlineKeyboardButton(
            text="Панель управления",
            callback_data=f"{'admin' if role == 'admin' else 'moder'}_panel",
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def retry_unban_kb(role: str):
    builder = InlineKeyboardBuilder()

    builder.add(InlineKeyboardButton(text="Попробовать снова", callback_data="unban"))
    builder.add(
        InlineKeyboardButton(
            text="Панель управления",
            callback_data=f"{'admin' if role == 'admin' else 'moder'}_panel",
        )
    )

    builder.adjust(1)
    return builder.as_markup()

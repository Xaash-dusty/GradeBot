from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def admin_panel():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Забанить", callback_data="ban", style=ButtonStyle.DANGER
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Разбанить",
            callback_data="unban",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Установить роль", callback_data="set_role", style=ButtonStyle.PRIMARY
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Получить пароль",
            callback_data="get_password",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Остановить бота", callback_data="stop_bot", style=ButtonStyle.DANGER
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Управление отзывами",
            callback_data="comment_panel",
            style=ButtonStyle.DANGER,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Данные", callback_data="data", style=ButtonStyle.PRIMARY
        )
    )

    builder.adjust(2)
    return builder.as_markup()


def moder_panel():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Забанить", callback_data="ban", style=ButtonStyle.DANGER
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Разбанить",
            callback_data="unban",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Управление отзывами",
            callback_data="comment_panel",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Данные", callback_data="data", style=ButtonStyle.PRIMARY
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def receiving_data_kb(role: str):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Пользователи", callback_data="user_list", style=ButtonStyle.SUCCESS
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Ученики", callback_data="person_list", style=ButtonStyle.SUCCESS
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Отзывы", callback_data="comment_list", style=ButtonStyle.PRIMARY
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Баны", callback_data="ban_list", style=ButtonStyle.PRIMARY
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Панель управления",
            callback_data=f"{'admin' if role == 'admin' else 'moder'}_panel",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def retry_change_role_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Попробовать снова",
            callback_data="set_role",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Панель управления",
            callback_data="admin_panel",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def retry_ban_kb(role: str):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Попробовать снова", callback_data="ban", style=ButtonStyle.SUCCESS
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Панель управления",
            callback_data=f"{'admin' if role == 'admin' else 'moder'}_panel",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def retry_unban_kb(role: str):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Попробовать снова", callback_data="unban", style=ButtonStyle.SUCCESS
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Панель управления",
            callback_data=f"{'admin' if role == 'admin' else 'moder'}_panel",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()

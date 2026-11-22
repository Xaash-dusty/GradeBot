from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def comment_menu():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Мои отзывы", callback_data="my_comments", style=ButtonStyle.SUCCESS
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Оставить отзыв",
            callback_data="leave_comment",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Удалить отзыв",
            callback_data="delete_comment",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Домой", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def comment_moderation_panel(role: str):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(text="Посмотреть отзывы", callback_data="comment_list")
    )
    builder.add(
        InlineKeyboardButton(
            text="Удалить отзывы", callback_data="comment_moder_delete"
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Панель управления",
            callback_data=f"{'admin' if role == 'admin' else 'moder'}_panel",
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def comment_delete_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Удалить отзыв",
            callback_data="delete_comment",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню отзывов", callback_data="comment_menu", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def comment_list_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Управление отзывами",
            callback_data="comment_panel",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Данные", callback_data="data", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()

from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def comment_menu():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Оставить отзыв",
            callback_data="leave_comment",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Мои отзывы", callback_data="my_comments", style=ButtonStyle.PRIMARY
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Удалить свой отзыв",
            callback_data="delete_comment",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Домой", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    builder.adjust()
    return builder.as_markup()

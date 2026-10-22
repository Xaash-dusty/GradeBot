import random

from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder


def start_menu():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Мое меню",
            callback_data="personal_menu",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню класса",
            callback_data="class_menu",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Мои четвертные оценки",
            callback_data="personal_final",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Последние кр/ср",
            callback_data="class_controls",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Профиль", callback_data="profile", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(2, 1, 1, 1)

    return builder.as_markup()


def profile_kb(is_anon: bool):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text=f"{'Выключить' if is_anon else 'Включить'} анонимность",
            callback_data=f"{'deanonymize' if is_anon else 'anonymize'}",
            style=ButtonStyle.DANGER if is_anon else ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Оставить комментарий", callback_data="comment", style=ButtonStyle.PRIMARY
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Домой", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def subjects_reply_kb(subjects):
    builder = ReplyKeyboardBuilder()

    for subject in subjects:
        builder.button(text=subject["subject"])

    builder.adjust(4)
    return builder.as_markup(
        resize_keyboard=True,
        input_field_placeholder=f"Пример: {random.choice(subjects)['subject']}",
    )


def back_kb(callback: str, text: str = "Назад"):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text=text, callback_data=callback, style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def confirm_kb(on_yes: str, on_no: str):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(text="Да", callback_data=on_yes, style=ButtonStyle.SUCCESS)
    )
    builder.add(
        InlineKeyboardButton(text="Нет", callback_data=on_no, style=ButtonStyle.DANGER)
    )

    builder.adjust(2)
    return builder.as_markup()

import random

from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder


def subjects_reply_kb(subjects):
    builder = ReplyKeyboardBuilder()

    for subject in subjects:
        builder.button(text=subject["subject"])

    builder.adjust(4)
    return builder.as_markup(
        resize_keyboard=True,
        input_field_placeholder=f"Пример: {random.choice(subjects)['subject']}",
    )


def personal_subject_kb(subject: str):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Выбрать другой предмет",
            callback_data="personal_subject",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text=f"Оценки класса. {subject}",
            callback_data=f"class_subject:{subject}",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню моих оценок",
            callback_data="personal_marks_menu:new_msg",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def class_subject_kb(subject: str):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Выбрать другой предмет",
            callback_data="class_subject",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text=f"Мои оценки. {subject}",
            callback_data=f"personal_subject:{subject}",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню оценок класса", callback_data="class_marks_menu:new_msg", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()
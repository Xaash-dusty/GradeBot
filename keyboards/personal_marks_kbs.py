import random

from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder


def personal_menu():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Все оценки", callback_data="personal_marks", style=ButtonStyle.SUCCESS
        )
    )

    builder.add(
        InlineKeyboardButton(
            text="Оценки по предмету",
            callback_data="personal_subject",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Четвертные оценки",
            callback_data="personal_final",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Последние оценки и работы",
            callback_data="personal_latest_menu",
            style=ButtonStyle.PRIMARY,
        )
    )

    builder.add(
        InlineKeyboardButton(
            text="Назад", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(2, 1, 1, 1)
    return builder.as_markup()


def personal_marks_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Получить в виде таблицы",
            callback_data="personal_marks_table",
            style=ButtonStyle.PRIMARY,
        )
    )

    builder.add(
        InlineKeyboardButton(
            text="Назад", callback_data="personal_menu", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def personal_latest_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Оценки за сегодня",
            callback_data="personal_today",
            style=ButtonStyle.PRIMARY,
        )
    )

    # Показать дату, работу, оценку, вес
    builder.add(
        InlineKeyboardButton(
            text="Оценки за неделю",
            callback_data="personal_week",
            style=ButtonStyle.PRIMARY,
        )
    )

    # ср и кр за последние 2 недели. Показать дату, работу, предмет, оценку, КАКОЙ СР БАЛЛ ТОГДА БЫЛ
    builder.add(
        InlineKeyboardButton(
            text="Последние кр/ср",
            callback_data="personal_latest_works",
            style=ButtonStyle.SUCCESS,
        )
    )

    builder.add(
        InlineKeyboardButton(
            text="Назад", callback_data="personal_menu", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(2, 1, 1)
    return builder.as_markup()


def personal_subjects_reply_kb(subjects):
    builder = ReplyKeyboardBuilder()

    for subject in subjects:
        builder.button(text=subject["subject"])

    builder.adjust(4)
    return builder.as_markup(
        resize_keyboard=True,
        input_field_placeholder=f"Пример: {random.choice(subjects)['subject']}",
    )


def under_personal_subject_kb(subject: str | None = None):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Сравнить с оценками других",
            callback_data=f"class_subject:{subject}",
            style=ButtonStyle.SUCCESS,
        )
    )

    builder.add(
        InlineKeyboardButton(
            text="Посмотреть другой предмет",
            callback_data="personal_subject",
            style=ButtonStyle.PRIMARY,
        )
    )

    builder.add(
        InlineKeyboardButton(
            text="Назад в меню", callback_data="personal_menu", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def personal_final_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="К оценкам", callback_data="personal_marks", style=ButtonStyle.PRIMARY
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Сравнить с другими",
            callback_data="class_final",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Назад в меню", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(2, 1)
    return builder.as_markup()

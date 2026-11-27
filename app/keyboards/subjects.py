import random

from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiosqlite import Row

from app.callbacks.subject import SubjectInfoCb, SubjectMarksCb


def _short_name(name: str) -> str:
    return name.split()[0]


def subjects_reply_kb(subjects: list[Row] | list[dict]):
    builder = ReplyKeyboardBuilder()

    for subject in subjects:
        builder.button(text=_short_name(subject["subject"]))

    builder.adjust(4)
    placeholder = (
        f"Пример: {_short_name(random.choice(subjects)['subject'])}"
        if subjects
        else "Введи название предмета"
    )
    return builder.as_markup(
        resize_keyboard=True,
        input_field_placeholder=placeholder,
    )


def subject_marks_kb(subject: str, is_class: bool):
    builder = InlineKeyboardBuilder()

    if is_class:
        other_cb = SubjectMarksCb(is_class=True).pack()
        switch_text = f"Мои оценки. {_short_name(subject)}"
        switch_cb = SubjectMarksCb(subject=subject, is_class=False).pack()
        menu_text = "Меню оценок класса"
        menu_cb = "class_marks_menu"
    else:
        other_cb = SubjectMarksCb(is_class=False).pack()
        switch_text = f"Оценки класса. {_short_name(subject)}"
        switch_cb = SubjectMarksCb(subject=subject, is_class=True).pack()
        menu_text = "Меню моих оценок"
        menu_cb = "personal_marks_menu"

    builder.add(
        InlineKeyboardButton(
            text="Выбрать другой предмет",
            callback_data=other_cb,
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text=switch_text,
            callback_data=switch_cb,
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text=menu_text,
            callback_data=menu_cb,
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def subjects_menu():
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text="Топ предметов", callback_data="subjects_lb", style=ButtonStyle.SUCCESS
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Выбрать предмет",
            callback_data=SubjectInfoCb().pack(),
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Главное меню", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    return builder.as_markup()


def subject_info_kb(subject: str):
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text=f"Мои оценки. {_short_name(subject)}",
            callback_data=SubjectMarksCb(subject=subject, is_class=False).pack(),
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text=f"Оценки класса. {_short_name(subject)}",
            callback_data=SubjectMarksCb(subject=subject, is_class=True).pack(),
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Меню предметов",
            callback_data="subjects_menu",
            style=ButtonStyle.DANGER,
        )
    )

    return builder.as_markup()

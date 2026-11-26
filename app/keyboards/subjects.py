import random

from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from app.callbacks.subject import ClassSubjectCb, PersonalSubjectCb


def subjects_reply_kb(subjects):
    builder = ReplyKeyboardBuilder()

    for subject in subjects:
        builder.button(text=subject["subject"].split()[0])

    builder.adjust(4)
    placeholder = (
        f"Пример: {random.choice(subjects)['subject']}"
        if subjects
        else "Введи название предмета"
    )
    return builder.as_markup(
        resize_keyboard=True,
        input_field_placeholder=placeholder,
    )


def subject_info_kb(subject: str, is_class: bool):
    builder = InlineKeyboardBuilder()

    if is_class:
        other_cb = ClassSubjectCb().pack()
        switch_text = f"Мои оценки. {subject.split()[0]}"
        switch_cb = PersonalSubjectCb(subject=subject).pack()
        menu_text = "Меню оценок класса"
        menu_cb = "class_marks_menu"
    else:
        other_cb = PersonalSubjectCb().pack()
        switch_text = f"Оценки класса. {subject.split()[0]}"
        switch_cb = ClassSubjectCb(subject=subject).pack()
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

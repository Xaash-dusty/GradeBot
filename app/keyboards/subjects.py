import random

from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiosqlite import Row

from app.callbacks.marks import MarksMenu
from app.callbacks.subject import SubjectCb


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
            callback_data=SubjectCb().pack(),
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Главное меню", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    return builder.as_markup()


_BACK_TARGETS = {
    "subjects": ("Меню предметов", "subjects_menu"),
    "my_marks": ("Меню моих оценок", MarksMenu(is_class=False).pack()),
    "class_marks": (
        "Меню оценок класса",
        MarksMenu(is_class=True).pack(),
    ),
}


def subject_card_kb(subject_id: int, active_tab: str, back: str):
    builder = InlineKeyboardBuilder()

    tabs = [
        ("info", "Обзор"),
        ("my", "Мои"),
        ("class", "Класс"),
    ]

    tab_buttons = [
        InlineKeyboardButton(
            text=f"• {title} •" if key == active_tab else title,
            callback_data=SubjectCb(
                subject_id=subject_id,
                tab=key,
                back=back,
                is_active_tab=key == active_tab,
            ).pack(),
            style=ButtonStyle.SUCCESS if key == active_tab else ButtonStyle.PRIMARY,
        )
        for key, title in tabs
    ]
    builder.row(*tab_buttons)

    builder.row(
        InlineKeyboardButton(
            text="Выбрать другой предмет",
            callback_data=SubjectCb(tab=active_tab, back=back).pack(),
            style=ButtonStyle.PRIMARY,
        )
    )

    back_text, back_cb = _BACK_TARGETS.get(back, _BACK_TARGETS["subjects"])
    builder.row(
        InlineKeyboardButton(
            text=back_text,
            callback_data=back_cb,
            style=ButtonStyle.DANGER,
        )
    )

    return builder.as_markup()


def subjects_leaderboard_kb():
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text="Выбрать предмет",
            callback_data=SubjectCb().pack(),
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

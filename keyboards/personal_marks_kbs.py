from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def personal_menu():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Все оценки", callback_data="personal_marks", style=ButtonStyle.SUCCESS
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Четвертные",
            callback_data="personal_final",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="По предмету",
            callback_data="personal_subject",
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
            text="Домой", callback_data="home", style=ButtonStyle.DANGER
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
            text="Вернуться в меню",
            callback_data="personal_menu",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def personal_latest_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="За сегодня",
            callback_data="personal_today",
            style=ButtonStyle.SUCCESS,
        )
    )
    # Показать дату, работу, оценку, вес
    builder.add(
        InlineKeyboardButton(
            text="За неделю",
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
            text="Вернуться в меню",
            callback_data="personal_menu",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(2, 1, 1)
    return builder.as_markup()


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
            text="Вернуться в меню",
            callback_data="personal_menu",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def personal_final_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="К оценкам", callback_data="personal_marks", style=ButtonStyle.SUCCESS
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Сравнить с другими",
            callback_data="class_final",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Вернуться в меню", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()

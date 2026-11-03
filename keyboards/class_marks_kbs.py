from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def class_menu():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Оценки каждого",
            callback_data="class_marks",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Четвертные оценки",
            callback_data="class_final",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="По предмету",
            callback_data="class_subject",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Последние работы",
            callback_data="class_works",
            style=ButtonStyle.PRIMARY,
        )
    )

    builder.add(
        InlineKeyboardButton(
            text="Домой", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(2, 2, 1)
    return builder.as_markup()


def class_marks_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Мои оценки",
            callback_data="personal_marks",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню класса", callback_data="class_menu", style=ButtonStyle.DANGER
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Домой", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def class_subject_kb(subject: str):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text=f"Мои оценки по предмету {subject}",
            callback_data=f"personal_subject:{subject}",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Другой предмет",
            callback_data="class_subject",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню класса", callback_data="class_menu", style=ButtonStyle.DANGER
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Домой", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def class_works_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="За сегодня",
            callback_data="class_works:1",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="За последние 3 дня",
            callback_data="class_works:3",
            style=ButtonStyle.SUCCESS,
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
            text="Меню класса", callback_data="class_menu", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(2, 1, 1)
    return builder.as_markup()


def class_final_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Мои четвертные оценки",
            callback_data="personal_final",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню класса", callback_data="class_menu", style=ButtonStyle.DANGER
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Домой", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def class_controls_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Мои кр/ср",
            callback_data="personal_controls",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню класса", callback_data="class_menu", style=ButtonStyle.DANGER
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Домой", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()
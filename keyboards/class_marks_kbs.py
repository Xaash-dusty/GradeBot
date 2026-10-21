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
    # Работы класса за последние 3 дня / день / последние 1-3 ср/кр работ. Кто как написал, какой вес и средний балл
    builder.add(
        InlineKeyboardButton(
            text="Последние работы",
            callback_data="class_works_menu",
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


def class_works_kb():
    builder = InlineKeyboardBuilder()

    # У скольки человек какие оценки по каким предметам за сегодня - Ученик - предмет - оценка - дата
    builder.add(
        InlineKeyboardButton(
            text="С сегодня",
            callback_data="class_works:1",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="С последних 3 дней",
            callback_data="class_works:3",
            style=ButtonStyle.SUCCESS,
        )
    )
    # Для каждой работы: дата, вес, предмет, название. А дальше таблица: ученик - оценка - возможно ср балл или еще что-то. Кол-во каких оценок
    builder.add(
        InlineKeyboardButton(
            text="Последние кр/ср",
            callback_data="class_controls",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Назад", callback_data="class_menu", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(2, 1, 1)
    return builder.as_markup()

from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.callbacks.subject import SubjectCb


def main_marks_menu():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Мои оценки",
            callback_data="personal_marks_menu:edit",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Оценки класса",
            callback_data="class_marks_menu:edit",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Главное меню", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def personal_marks_menu():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Все оценки", callback_data="personal_marks", style=ButtonStyle.SUCCESS
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Средние и итоговые",
            callback_data="personal_final",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Оценки по предмету",
            callback_data=SubjectCb(tab="my", back="my_marks").pack(),
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню оценок", callback_data="marks_menu", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def class_marks_menu():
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
            text="Сравнение с классом",
            callback_data="class_final",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Оценки по предмету",
            callback_data=SubjectCb(tab="class", back="class_marks").pack(),
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню оценок", callback_data="marks_menu", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def personal_all_marks_kb(is_table: bool):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text=f"Получить {'в обычном виде' if is_table else 'таблицей'}",
            callback_data=f"personal_marks{'' if is_table else '_table'}",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Средние и итоговые",
            callback_data="personal_final",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Оценки других учеников",
            callback_data="class_marks",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню моих оценок",
            callback_data="personal_marks_menu",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def personal_final_kb(is_table: bool):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text=f"Получить {'в обычном виде' if is_table else 'таблицей'}",
            callback_data=f"personal_final{'' if is_table else '_table'}",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Посмотреть все оценки",
            callback_data="personal_marks",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Сравнить с классом",
            callback_data="class_final",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню моих оценок",
            callback_data="personal_marks_menu",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def class_all_marks_kb(page: int, total_pages: int):
    builder = InlineKeyboardBuilder()

    navigation: list[InlineKeyboardButton] = []
    if page > 0:
        navigation.append(
            InlineKeyboardButton(
                text="‹ Назад",
                callback_data=f"class_marks:page:{page - 1}",
                style=ButtonStyle.PRIMARY,
            )
        )
    if page < total_pages - 1:
        navigation.append(
            InlineKeyboardButton(
                text="Вперёд ›",
                callback_data=f"class_marks:page:{page + 1}",
                style=ButtonStyle.PRIMARY,
            )
        )

    if navigation:
        builder.row(*navigation)

    builder.row(
        InlineKeyboardButton(
            text="Средние оценки класса",
            callback_data="class_final",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Мои оценки",
            callback_data="personal_marks",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Меню оценок класса",
            callback_data="class_marks_menu",
            style=ButtonStyle.DANGER,
        )
    )

    return builder.as_markup()


def class_final_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Оценки каждого ученика",
            callback_data="class_marks",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Мои итоговые оценки",
            callback_data="personal_final",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню оценок класса",
            callback_data="class_marks_menu",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()

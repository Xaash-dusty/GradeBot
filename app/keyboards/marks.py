from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.callbacks.marks import ClassMarksPag, MarksMenu, PersonalMarksView
from app.callbacks.subject import SubjectCb


def main_marks_menu():
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text="Мои оценки",
            callback_data=MarksMenu(is_class=False, do_edit=True).pack(),
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Оценки класса",
            callback_data=MarksMenu(is_class=True, do_edit=True).pack(),
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Главное меню", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    return builder.as_markup()


def personal_marks_menu():
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text="Все оценки",
            callback_data=PersonalMarksView().pack(),
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Средние и итоговые",
            callback_data=PersonalMarksView(is_final=True).pack(),
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Оценки по предмету",
            callback_data=SubjectCb(tab="my", back="my_marks").pack(),
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Меню оценок", callback_data="marks_menu", style=ButtonStyle.DANGER
        )
    )

    return builder.as_markup()


def personal_all_marks_kb(is_table: bool):
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text=f"Получить {'таблицей' if is_table else 'в обычном виде'}",
            callback_data=PersonalMarksView(is_table=is_table).pack(),
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Средние и итоговые",
            callback_data=PersonalMarksView(is_final=True).pack(),
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Оценки других учеников",
            callback_data=ClassMarksPag(force_reload=True).pack(),
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Меню моих оценок",
            callback_data=MarksMenu(is_class=False).pack(),
            style=ButtonStyle.DANGER,
        )
    )

    return builder.as_markup()


def personal_final_kb(is_table: bool):
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text=f"Получить {'таблицей' if is_table else 'в обычном виде'}",
            callback_data=PersonalMarksView(is_final=True, is_table=is_table).pack(),
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Посмотреть все оценки",
            callback_data=PersonalMarksView().pack(),
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Сравнить с классом",
            callback_data="class_final",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Меню моих оценок",
            callback_data=MarksMenu(is_class=False).pack(),
            style=ButtonStyle.DANGER,
        )
    )

    return builder.as_markup()


def class_marks_menu():
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text="Оценки каждого",
            callback_data=ClassMarksPag(force_reload=True).pack(),
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Сравнить итоговые оценки",
            callback_data="class_final",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Оценки по предмету",
            callback_data=SubjectCb(tab="class", back="class_marks").pack(),
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Меню оценок", callback_data="marks_menu", style=ButtonStyle.DANGER
        )
    )

    return builder.as_markup()


def class_all_marks_kb(page: int, total_pages: int):
    builder = InlineKeyboardBuilder()

    navigation: list[InlineKeyboardButton] = []
    if page > 0:
        navigation.append(
            InlineKeyboardButton(
                text="‹ Назад",
                callback_data=ClassMarksPag(page=page - 1).pack(),
                style=ButtonStyle.PRIMARY,
            )
        )
    if page < total_pages - 1:
        navigation.append(
            InlineKeyboardButton(
                text="Вперёд ›",
                callback_data=ClassMarksPag(page=page + 1).pack(),
                style=ButtonStyle.PRIMARY,
            )
        )

    if navigation:
        builder.row(*navigation)

    builder.row(
        InlineKeyboardButton(
            text="Сравнить итоговые оценки",
            callback_data="class_final",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Мои оценки",
            callback_data=PersonalMarksView().pack(),
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Меню оценок класса",
            callback_data=MarksMenu(is_class=True).pack(),
            style=ButtonStyle.DANGER,
        )
    )

    return builder.as_markup()


def class_final_kb():
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text="Оценки каждого ученика",
            callback_data=ClassMarksPag(force_reload=True).pack(),
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Мои итоговые оценки",
            callback_data=PersonalMarksView(is_final=True).pack(),
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Меню оценок класса",
            callback_data=MarksMenu(is_class=True).pack(),
            style=ButtonStyle.DANGER,
        )
    )

    return builder.as_markup()

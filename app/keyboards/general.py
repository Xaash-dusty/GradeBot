from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu():
    builder = InlineKeyboardBuilder()

    # TODO Добавить еще кнопки Уроки и Предметы
    builder.row(
        InlineKeyboardButton(
            text="Оценки",
            callback_data="marks_menu",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Работы",
            callback_data="works_menu",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Предметы", callback_data="subjects_menu", style=ButtonStyle.SUCCESS
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Профиль", callback_data="profile", style=ButtonStyle.PRIMARY
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Отзывы", callback_data="comment_menu", style=ButtonStyle.DANGER
        )
    )

    return builder.as_markup()


def profile_kb(is_anon: bool):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text=f"{'Выключить' if is_anon else 'Включить'} анонимность",
            callback_data=f"{'deanonymize' if is_anon else 'anonymize'}",
            style=ButtonStyle.DANGER if is_anon else ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Главное меню", callback_data="home", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def back_kb(callback: str, text: str = "Назад"):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text=text, callback_data=callback, style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def confirm_kb(on_yes: str, on_no: str):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(text="Да", callback_data=on_yes, style=ButtonStyle.SUCCESS)
    )
    builder.add(
        InlineKeyboardButton(text="Нет", callback_data=on_no, style=ButtonStyle.DANGER)
    )

    builder.adjust(2)
    return builder.as_markup()

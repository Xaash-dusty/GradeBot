from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def start_menu(is_active=True):
    builder = InlineKeyboardBuilder()

    if is_active:
        builder.add(
            InlineKeyboardButton(
                text="Мои оценки",
                callback_data="personal_menu",
                style=ButtonStyle.SUCCESS,
            )
        )
        builder.add(
            InlineKeyboardButton(
                text="Четвертные оценки",
                callback_data="personal_final",
                style=ButtonStyle.SUCCESS,
            )
        )
    else:
        builder.add(
            InlineKeyboardButton(
                text="Активировать аккаунт",
                callback_data="activation",
                style=ButtonStyle.SUCCESS,
            )
        )
    builder.add(
        InlineKeyboardButton(
            text="Оценки класса",
            callback_data="class_menu",
            style=ButtonStyle.DANGER,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Посмотреть топ", callback_data="class_top", style=ButtonStyle.DANGER
        )
    )
    # Это уже как бы быстрый лоступ с ним потом разберемся
    builder.add(
        InlineKeyboardButton(
            text="Оценки по последним кр/ср",
            callback_data="class_latest_works",
            style=ButtonStyle.PRIMARY,
        )
    )

    builder.add(
        InlineKeyboardButton(
            text="Профиль", callback_data="profile", style=ButtonStyle.PRIMARY
        )
    )

    if is_active:
        builder.adjust(2, 2, 1, 1)
    else:
        builder.adjust(1, 2, 1, 1)

    return builder.as_markup()


def profile_kb(is_active: bool, is_anon: bool):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text=f"{'Деактивировать' if is_active else 'Активировать'} аккаунт",
            callback_data=f"profile:{'deactivate' if is_active else 'activate'}",
            style=ButtonStyle.DANGER if is_active else ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text=f"{'Выключить' if is_anon else 'Включить'} анонимность",
            callback_data=f"profile:{'deanonymize' if is_anon else 'anonymize'}",
            style=ButtonStyle.DANGER if is_anon else ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Назад в меню", callback_data="home", style=ButtonStyle.PRIMARY
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Оставить отзыв", callback_data="comment", style=ButtonStyle.PRIMARY
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def back_kb(callback):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Назад", callback_data=callback, style=ButtonStyle.DANGER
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

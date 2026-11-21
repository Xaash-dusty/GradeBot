from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_works_menu():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Мои работы",
            callback_data="personal_works_menu",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Работы класса",
            callback_data="class_works_menu",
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


def personal_works_menu():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Обычные работы",
            callback_data="personal_works",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Контрольные и самостоятельные",
            callback_data="personal_controls",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню работ",
            callback_data="works_menu",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def class_works_menu():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Сегодняшние работы",
            callback_data="class_works:1",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Работы за последние 3 дня",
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
            text="Меню работ", callback_data="works_menu", style=ButtonStyle.DANGER
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def personal_works_kb(page: int, total_pages: int):
    builder = InlineKeyboardBuilder()

    navigation: list[InlineKeyboardButton] = []
    if page > 0:
        navigation.append(
            InlineKeyboardButton(
                text="‹ Назад",
                callback_data=f"personal_works:page:{page - 1}",
                style=ButtonStyle.PRIMARY,
            )
        )
    if page < total_pages - 1:
        navigation.append(
            InlineKeyboardButton(
                text="Вперёд ›",
                callback_data=f"personal_works:page:{page + 1}",
                style=ButtonStyle.PRIMARY,
            )
        )

    if navigation:
        builder.row(*navigation)

    builder.row(
        InlineKeyboardButton(
            text="Мои кр/ср",
            callback_data="personal_controls",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Работы класса", callback_data="заглушка", style=ButtonStyle.PRIMARY
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="Меню моих работ",
            callback_data="personal_works_menu",
            style=ButtonStyle.DANGER,
        )
    )

    return builder.as_markup()


def personal_controls_kb():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Кр/ср класса",
            callback_data="class_controls",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню моих работ",
            callback_data="personal_works_menu",
            style=ButtonStyle.DANGER,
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
            text="Меню работ класса",
            callback_data="class_works_menu",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()


def class_works_kb(period: int):
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Кр/ср класса",
            callback_data="class_controls",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text=f"Работы за {'3 дня' if period == 1 else 'сегодня'}",
            callback_data=f"class_works:{3 if period == 1 else 1}",
            style=ButtonStyle.PRIMARY,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Меню работ класса",
            callback_data="class_works_menu",
            style=ButtonStyle.DANGER,
        )
    )

    builder.adjust(1)
    return builder.as_markup()

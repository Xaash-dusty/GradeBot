from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.callbacks.works_pag import ClassWorksPag, PersonalWorksPag


def main_works_menu():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Мои работы",
            callback_data="personal_works_menu:edit",
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Работы класса",
            callback_data="class_works_menu:edit",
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
            text="Все работы",
            callback_data=PersonalWorksPag(is_controls=False, force_reload=True).pack(),
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Контрольные и самостоятельные",
            callback_data=PersonalWorksPag(is_controls=True, force_reload=True).pack(),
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


def personal_works_kb(page: int, total_pages: int, is_controls: bool):
    builder = InlineKeyboardBuilder()

    navigation: list[InlineKeyboardButton] = []
    if page > 0:
        navigation.append(
            InlineKeyboardButton(
                text="‹ Назад",
                callback_data=PersonalWorksPag(
                    is_controls=is_controls, page=page - 1
                ).pack(),
                style=ButtonStyle.PRIMARY,
            )
        )
    if page < total_pages - 1:
        navigation.append(
            InlineKeyboardButton(
                text="Вперёд ›",
                callback_data=PersonalWorksPag(
                    is_controls=is_controls, page=page + 1
                ).pack(),
                style=ButtonStyle.PRIMARY,
            )
        )

    if navigation:
        builder.row(*navigation)

    if is_controls:
        builder.row(
            InlineKeyboardButton(
                text="Все работы",
                callback_data=PersonalWorksPag(
                    is_controls=False, force_reload=True
                ).pack(),
                style=ButtonStyle.SUCCESS,
            )
        )
        builder.row(
            InlineKeyboardButton(
                text="Кр/ср класса",
                callback_data=ClassWorksPag(is_controls=True, force_reload=True).pack(),
                style=ButtonStyle.PRIMARY,
            )
        )
    else:
        builder.row(
            InlineKeyboardButton(
                text="Мои кр/ср",
                callback_data=PersonalWorksPag(
                    is_controls=True, force_reload=True
                ).pack(),
                style=ButtonStyle.SUCCESS,
            )
        )
        builder.row(
            InlineKeyboardButton(
                text="Работы класса",
                callback_data=ClassWorksPag(
                    is_controls=False, force_reload=True
                ).pack(),
                style=ButtonStyle.PRIMARY,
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


def class_works_menu():
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(
            text="Все работы",
            callback_data=ClassWorksPag(is_controls=False, force_reload=True).pack(),
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.add(
        InlineKeyboardButton(
            text="Контрольные и самостоятельные",
            callback_data=ClassWorksPag(is_controls=True, force_reload=True).pack(),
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


def class_works_kb(page: int, total_pages: int, is_controls: bool):
    builder = InlineKeyboardBuilder()

    navigation: list[InlineKeyboardButton] = []
    if page > 0:
        navigation.append(
            InlineKeyboardButton(
                text="‹ Назад",
                callback_data=ClassWorksPag(
                    is_controls=is_controls, page=page - 1
                ).pack(),
                style=ButtonStyle.PRIMARY,
            )
        )
    if page < total_pages - 1:
        navigation.append(
            InlineKeyboardButton(
                text="Вперёд ›",
                callback_data=ClassWorksPag(
                    is_controls=is_controls, page=page + 1
                ).pack(),
                style=ButtonStyle.PRIMARY,
            )
        )

    if navigation:
        builder.row(*navigation)

    if is_controls:
        builder.row(
            InlineKeyboardButton(
                text="Обычные работы",
                callback_data=ClassWorksPag(
                    is_controls=False, force_reload=True
                ).pack(),
                style=ButtonStyle.SUCCESS,
            )
        )
        builder.row(
            InlineKeyboardButton(
                text="Мои кр/ср",
                callback_data=PersonalWorksPag(
                    is_controls=True, force_reload=True
                ).pack(),
                style=ButtonStyle.PRIMARY,
            )
        )
    else:
        builder.row(
            InlineKeyboardButton(
                text="Контрольные и самостоятельные",
                callback_data=ClassWorksPag(is_controls=True, force_reload=True).pack(),
                style=ButtonStyle.SUCCESS,
            )
        )
        builder.row(
            InlineKeyboardButton(
                text="Мои работы",
                callback_data=PersonalWorksPag(
                    is_controls=False, force_reload=True
                ).pack(),
                style=ButtonStyle.PRIMARY,
            )
        )

    builder.row(
        InlineKeyboardButton(
            text="Меню работ класса",
            callback_data="class_works_menu",
            style=ButtonStyle.DANGER,
        )
    )

    return builder.as_markup()

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from keyboards.class_marks_kbs import class_latest_kb, class_menu
from keyboards.common_menus import back_kb
from middlewares.get_anonymity_mw import GetAnonymityMiddleware

router = Router()
router.message.middleware(GetAnonymityMiddleware())
router.callback_query.middleware(GetAnonymityMiddleware())


@router.message(Command("class_menu"))
@router.callback_query(F.data == "class_menu")
async def cmd_class_menu(event: Message | CallbackQuery):
    is_message = isinstance(event, Message)
    if is_message:
        await event.answer("Меню класса", reply_markup=class_menu())
    else:
        await event.message.edit_text("Меню класса", reply_markup=class_menu())
        await event.answer()


@router.message(Command("class_latest"))
@router.callback_query(F.data == "class_latest_menu")
async def cmd_class_latest(event: Message | CallbackQuery):
    is_message = isinstance(event, Message)
    if is_message:
        await event.answer(
            "Последние оценки и работы класса (Меню)", reply_markup=class_latest_kb()
        )
    else:
        await event.message.edit_text(
            "Последние оценки и работы класса (Меню)", reply_markup=class_latest_kb()
        )
        await event.answer()


@router.message(Command("class_latest_works"))
@router.callback_query(F.data == "class_latest_works")
async def cmd_class_latest_works(event: Message | CallbackQuery):
    is_message = isinstance(event, Message)
    if is_message:
        await event.answer(
            "Последние кр/ср класса", reply_markup=back_kb(callback="class_latest_menu")
        )
    else:
        await event.message.edit_text(
            "Последние кр/ср класса", reply_markup=back_kb(callback="class_latest_menu")
        )
        await event.answer()


@router.message(Command("class_final"))
@router.callback_query(F.data == "class_final")
async def cmd_class_final(event: Message | CallbackQuery):
    is_message = isinstance(event, Message)

    text = "Четвертные оценки класса"
    if is_message:
        await event.answer(text, reply_markup=back_kb(callback="class_menu"))
    else:
        await event.message.edit_text(text, reply_markup=back_kb(callback="class_menu"))
        await event.answer()


@router.message(Command("class_subject"))
@router.callback_query(F.data.startswith("class_subject"))
async def cmd_class_subject(event: Message | CallbackQuery):
    is_message = isinstance(event, Message)
    if is_message:
        await event.answer(
            "Оценки класса по предмету", reply_markup=back_kb(callback="class_menu")
        )
    else:
        await event.message.edit_text(
            "Оценки класса по предмету",
            reply_markup=back_kb(callback="class_menu"),
        )
        await event.answer()

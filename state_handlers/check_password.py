import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from aiosqlite import Connection

from database.dnevnik_account import (
    create_account,
    get_person_id_by_password,
    is_valid_person_id,
)
from database.exceptions import CreateAccountError

logger = logging.getLogger(__name__)


class AuthStates(StatesGroup):
    waiting_for_password = State()


router = Router()


@router.message(AuthStates.waiting_for_password, F.text, ~F.text.startswith("/"))
async def on_password(message: Message, state: FSMContext, db: Connection):
    tg_id = message.from_user.id
    password = message.text
    person_id = await get_person_id_by_password(db=db, password=password)

    if person_id is None:
        await message.answer(
            "❌ Неверный пароль. Попробуй еще раз или напиши мне @Xaash_dusty"
        )
        logger.warning(
            "Пользователь ввел неверный пароль\n"
            f"Id: {tg_id} | Password: {password} | Person_id: {person_id}"
        )
        return

    if not await is_valid_person_id(db=db, person_id=person_id):
        await message.answer(
            "Произошла какая-то ошибка. Такой аккаунт уже существует\n\nПопробуй еще раз или обратись ко мне @Xaash_dusty"
        )
        return

    try:
        await create_account(db=db, tg_id=tg_id, person_id=person_id)
    except CreateAccountError:
        await message.answer(
            "Не удалось создать аккаунт по неизвестной причине\n\nПопробуй еще раз или обратись ко мне @Xaash_dusty"
        )
    else:
        await message.answer(
            "Аккаунт создан, теперь ты можешь отслеживать свои оценки, сравнивать их с оценками одноклассников и многое другое\n\nДля более подробной информации /help"
        )
        await state.clear()


@router.message(AuthStates.waiting_for_password)
async def on_invalid_password(message: Message):
    if message.text is not None and message.text.startswith("/"):
        await message.answer(
            "В данный момент комнады недоступны. Сначала ты должен ввести пароль"
        )
        return
    await message.answer("Ты должен ввести 8-значный пароль (текст)")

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
from database.exceptions import AlreadyBanError, CreateAccountError
from database.user_account import ban_user

logger = logging.getLogger(__name__)


class AuthStates(StatesGroup):
    waiting_for_password = State()


router = Router()


@router.message(AuthStates.waiting_for_password, F.text, ~F.text.startswith("/"))
async def on_password(message: Message, state: FSMContext, db: Connection):
    if len(message.text.strip()) != 8:
        await message.answer("Пароль должен состоят из 8 символов\n\nОжидаю пароль...")
        return

    tg_id: int = message.from_user.id
    password: str = message.text
    person_id: int | None = await get_person_id_by_password(db=db, password=password)

    if person_id is None:
        data: dict = await state.get_data()
        current_attempt: int = data["attempt"] + 1
        await state.update_data(attempt=current_attempt)

        if current_attempt >= 3:
            try:
                await ban_user(
                    db=db, tg_id=tg_id, cause="Превышено кол-во попыток ввода пароля"
                )
            except AlreadyBanError:
                logger.error(
                    "Забаненный пользователь смог ввести пароль более 2 раз, но не получилось отправить его в бан вновь\n"
                    f"Id: {tg_id} | Attempt: {current_attempt}"
                )
                await message.answer(
                    "Ты уже забанен. Не понимаю, как ты вообще смог ввести пароль"
                )
            else:
                await message.answer(
                    "Ты забанен по причине превышение кол-ва попыток ввода пароля. Если хочешь жаловаться, то пожалуйста @Xaash_dusty"
                )
            return

        await message.answer(
            f"❌ Неверный пароль. Осталось попыток: {3 - current_attempt}. Попробуй еще раз\n"
            "Если возникли трудности, то напиши мне @Xaash_dusty\n\n"
            "Ожидаю пароль..."
        )
        logger.warning(
            "Пользователь ввел неверный пароль\n"
            f"Id: {tg_id} | Password: {password} | Person_id: {person_id} | Remains: {3 - current_attempt}"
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
async def on_invalid_password(message: Message, state: FSMContext):
    data: dict = await state.get_data()
    remains: int = 3 - data["attempt"]
    if message.text is not None and message.text.startswith("/"):
        await message.answer(
            f"В данный момент комнады недоступны. Сначала ты должен ввести пароль. Осталось попыток: {remains}\n"
            "Если возникли трудности, то напиши мне @Xaash_dusty\n\n"
            "Ожидаю пароль..."
        )
        return
    await message.answer(
        f"Ты должен ввести 8-значный пароль. Осталось попыток: {remains}\n"
        "Если возникли трудности, то напиши мне @Xaash_dusty\n\n"
        "Ожидаю пароль..."
    )

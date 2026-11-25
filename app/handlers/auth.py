import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, User
from aiosqlite import Connection

from app.database.exceptions import AlreadyBanError, CreateAccountError
from app.database.users.accounts import create_account, has_person_account
from app.database.users.bans import ban_user
from app.database.users.credentials import get_person_id_by_password
from app.middlewares.smart_reply import ReplyFunc
from app.notifications import notify_admin
from app.states.auth import AuthState

logger = logging.getLogger(__name__)
router = Router()


@router.message(AuthState.waiting_for_password, F.text, ~F.text.startswith("/"))
async def on_password(
    message: Message, state: FSMContext, db: Connection, reply: ReplyFunc
):
    password: str = message.text.strip()
    if len(password) != 8:
        await message.answer("Пароль должен состоять из 8 символов\n\nОжидаю пароль...")
        return

    user: User | None = message.from_user
    person_id: int | None = await get_person_id_by_password(db=db, password=password)

    if person_id is None:
        data: dict = await state.get_data()
        current_attempt: int = data["attempt"] + 1
        await state.update_data(attempt=current_attempt)

        if current_attempt >= 3:
            try:
                await ban_user(
                    db=db, tg_id=user.id, cause="Превышено кол-во попыток ввода пароля"
                )
            except AlreadyBanError:
                logger.error(
                    "Забаненный пользователь смог ввести пароль более 2 раз, но не получилось отправить его в бан вновь\n"
                    f"ID: {user.id} | User: {user.username} | Name: {user.first_name} | Attempt: {current_attempt}"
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
            f"ID: {user.id} | User: {user.username} | Name: {user.first_name} | "
            f"Password: {password} | Person_id: {person_id} | Remains: {3 - current_attempt}"
        )
        return

    if await has_person_account(db=db, person_id=person_id):
        await message.answer(
            "Произошла какая-то ошибка. Такой аккаунт уже существует\n\nПопробуй еще раз или обратись ко мне @Xaash_dusty"
        )
        logger.warning(
            "При попытке создать аккаунт, такой person_id оказался привязан к другому аккаунту\n"
            f"ID: {user.id} | User: {user.username} | Name: {user.first_name} | Person_id: {person_id}"
        )
        return

    try:
        await create_account(db=db, tg_id=user.id, person_id=person_id)
    except CreateAccountError:
        await message.answer(
            "Не удалось создать аккаунт по неизвестной причине\n\nПопробуй еще раз или обратись ко мне @Xaash_dusty"
        )
    else:
        await notify_admin(
            bot=message.bot, text=f"{user.mention_html('Пользователь')} создал аккаунт"
        )
        await reply(
            "Аккаунт создан, теперь ты можешь отслеживать свои оценки, сравнивать их с оценками одноклассников и многое другое\n\nДля более подробной информации /help"
        )


@router.message(AuthState.waiting_for_password)
async def on_invalid_password(message: Message, state: FSMContext):
    data: dict = await state.get_data()
    remains: int = 3 - data["attempt"]
    if message.text is not None and message.text.startswith("/"):
        await message.answer(
            f"В данный момент команды недоступны. Сначала ты должен ввести пароль. Осталось попыток: {remains}\n"
            "Если возникли трудности, то напиши мне @Xaash_dusty\n\n"
            "Ожидаю пароль..."
        )
        return

    await message.answer(
        f"Ты должен ввести 8-значный пароль. Осталось попыток: {remains}\n"
        "Если возникли трудности, то напиши мне @Xaash_dusty\n\n"
        "Ожидаю пароль..."
    )

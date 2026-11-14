import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from aiosqlite import Connection, Row

from app.admin_notifier import notify_admin
from app.database.exceptions import UserDataNotFound
from app.database.users.accounts import has_user_account
from app.database.users.moderation import get_ban_info, is_banned
from app.database.users.registration import is_new_user, remember_user
from app.database.users.roles import get_role

msg_logger = logging.getLogger("messages")
logger = logging.getLogger(__name__)


class UserSessionOuterMiddleware(BaseMiddleware):
    def __init__(self, db: Connection):
        self.db = db
        super().__init__()

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if not user:
            return await handler(event, data)

        data["db"] = self.db

        if await is_new_user(db=self.db, tg_id=user.id):
            await notify_admin(
                bot=event.bot, text="Получено сообщение от нового пользователя"
            )

        await remember_user(
            db=self.db,
            tg_id=user.id,
            first_name=user.first_name,
            username=user.username,
        )

        if await is_banned(db=self.db, tg_id=user.id):
            ban_info: Row = await get_ban_info(db=self.db, tg_id=user.id)
            cause: str = ban_info["cause"]
            date: str = ban_info["ban_date"]

            text = f"❌ Вы забанены\nДата: {date}\nПричина: {cause}\n\bСвязаться со мной @Xaash_dusty"
            if isinstance(event, Message):
                await event.answer(text)
            elif isinstance(event, CallbackQuery):
                await event.answer(text, show_alert=True)

            return

        try:
            role: str = await get_role(db=self.db, tg_id=user.id)
        except UserDataNotFound:
            role = "guest"
            logger.error(
                f"Не удалось получить роль пользователя, установлена роль {role}\n"
                f"ID: {user.id} | User: {user.username} | Name: {user.first_name}"
            )

        has_acc: bool = await has_user_account(db=self.db, tg_id=user.id)

        data["role"] = role
        data["has_acc"] = has_acc

        if isinstance(event, Message):
            msg_logger.info(
                f"ID: {user.id} | User: @{user.username} | Name: {user.first_name} | Role: {role} | Has_account: {has_acc} | Text: {event.text}"
            )
        elif isinstance(event, CallbackQuery):
            msg_logger.info(
                f"ID: {user.id} | User: @{user.username} | Name: {user.first_name} | Role: {role} | Has_account: {has_acc} | Callback: {event.data}"
            )

        return await handler(event, data)

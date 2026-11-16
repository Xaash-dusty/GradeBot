import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject, User
from aiosqlite import Connection, Row

from app.admin_notifier import notify_admin
from app.database.users.moderation import get_ban_info, is_banned
from app.database.users.registration import is_new_user, remember_user

logger = logging.getLogger(__name__)


class UserCheckMiddleware(BaseMiddleware):
    def __init__(self, db: Connection):
        self.db = db
        super().__init__()

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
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

        return await handler(event, data)

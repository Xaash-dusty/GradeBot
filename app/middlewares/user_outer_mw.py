import logging
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from aiosqlite import Connection

from app.database.user_account import (
    add_user,
    get_ban_info,
    get_role,
    has_account,
    is_banned,
)

logger = logging.getLogger(__name__)

msg_logger = logging.getLogger("messages")
msg_logger.setLevel(logging.DEBUG)
msg_logger.propagate = False

msg_log_path = session_log_path = (
    Path(__file__).resolve().parent.parent.parent / "data" / "logs" / "messages_logs.log"
)
msg_file_hndl = logging.FileHandler(
    filename=msg_log_path, mode="a", encoding="utf-8"
)
msg_file_hndl.setLevel(logging.DEBUG)

msg_formatter = logging.Formatter(
    fmt="%(asctime)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
)
msg_file_hndl.setFormatter(msg_formatter)
msg_logger.addHandler(msg_file_hndl)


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

        await add_user(
            db=self.db,
            tg_id=user.id,
            first_name=user.first_name,
            username=user.username,
        )

        if await is_banned(db=self.db, tg_id=user.id):
            ban_info: dict[str, str] = await get_ban_info(db=self.db, tg_id=user.id)
            cause: str = ban_info["cause"]
            date: str = ban_info["date"]

            text = f"❌ Вы забанены\nДата: {date}\nПричина: {cause}"
            if isinstance(event, Message):
                await event.answer(text)
            elif isinstance(event, CallbackQuery):
                await event.answer(text, show_alert=True)

            return

        role: str = await get_role(db=self.db, tg_id=user.id)
        has_acc: bool = await has_account(db=self.db, tg_id=user.id)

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

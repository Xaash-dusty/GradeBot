import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User
from aiosqlite import Connection

from app.database.exceptions import UserDataNotFound
from app.database.users.accounts import has_user_account
from app.database.users.roles import get_role

logger = logging.getLogger(__name__)


class AccountParametersMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        if not user:
            return await handler(event, data)

        db: Connection = data["db"]

        try:
            role: str = await get_role(db=db, tg_id=user.id)
        except UserDataNotFound:
            role = "guest"
            logger.error(
                f"Не удалось получить роль пользователя, установлена роль {role}\n"
                f"ID: {user.id} | User: {user.username} | Name: {user.first_name}"
            )

        has_acc: bool = await has_user_account(db=db, tg_id=user.id)

        data["role"] = role
        data["has_acc"] = has_acc

        return await handler(event, data)

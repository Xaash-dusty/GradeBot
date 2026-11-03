import logging

from aiosqlite import Connection

from database.exceptions import (
    AlreadyBanError,
    UnknownRoleIdError,
    UnknownTelegramIdError,
)

logger = logging.getLogger(__name__)


async def change_role(db: Connection, tg_id: int, new_role: str) -> None:
    async with db.execute(
        """SELECT u.telegram_id AS tg_id, u.first_name AS first_name, u.username AS username, r.name AS old_role, r_n.id AS new_role_id
        FROM users AS u
        LEFT JOIN user_roles AS u_r ON u.telegram_id = u_r.telegram_id
        LEFT JOIN roles AS r ON r.id = u_r.role_id
        LEFT JOIN roles AS r_n ON r_n.name = ?
        WHERE tg_id = ?
        """,
        (new_role, tg_id),
    ) as cursor:
        row = await cursor.fetchone()
        if row is None:
            logger.warning(
                f"При попытке изменить роль не удалось найти пользователя ID: {tg_id}"
            )
            raise UnknownTelegramIdError()
        if not row["new_role_id"]:
            logger.warning(
                f"При попытке изменить роль не удалось найти роль Role: {new_role}"
            )
            raise UnknownRoleIdError()

        await db.execute(
            "UPDATE user_roles SET role_id = ? WHERE telegram_id = ?",
            (row["new_role_id"], tg_id),
        )
        await db.commit()
        logger.info(
            "Роль пользователя изменена\n"
            f"ID: {tg_id} | User: {row['username']} | Name: {row['first_name']} | "
            f"Old role: {row['old_role']} | New role: {new_role}"
        )


async def ban_user(db: Connection, tg_id: int, cause: str | None) -> None:
    if cause is not None:
        query = "INSERT OR IGNORE INTO bans (telegram_id, cause) VALUES (?, ?) RETURNING cause"
        params = (tg_id, cause)
    else:
        query = "INSERT OR IGNORE INTO bans (telegram_id) VALUES (?) RETURNING cause"
        params = (tg_id,)

    async with db.execute(query, params) as cursor:
        row = await cursor.fetchone()
        await db.commit()
        if row is None:
            logger.warning(
                f"Не удалось забанить пользователя так как он уже в бане\nID: {tg_id} | Cause: {row['cause']}"
            )
            raise AlreadyBanError()
        logger.info(f"Пользователь забанен\nID: {tg_id} | Cause: {row['cause']}")

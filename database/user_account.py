import logging

from aiosqlite import Connection

from database.exceptions import (
    AlreadyBanError,
    UnknownRoleIdError,
    UnknownTelegramIdError,
)

logger = logging.getLogger(__name__)


async def add_user(
    db: Connection,
    tg_id: int,
    first_name: str,
    username: str | None = None,
) -> None:
    query = """INSERT INTO users (telegram_id, username, first_name) VALUES (?, ?, ?)
        ON CONFLICT DO UPDATE SET username = excluded.username, first_name = excluded.first_name, last_activity = datetime("now")
        RETURNING id, last_activity, registration_date"""
    async with db.execute(query, (tg_id, username, first_name)) as cursor:
        row = await cursor.fetchone()
        if row["registration_date"] == row["last_activity"]:
            logger.info(
                f"Новый пользователь\nId: {tg_id} | User: {username} | Name: {first_name}"
            )

    async with db.execute(
        "INSERT OR IGNORE INTO user_roles (telegram_id) VALUES (?) RETURNING role_id",
        (tg_id,),
    ) as cursor:
        row = await cursor.fetchone()
        if row is not None:
            logger.info(
                f"Пользователю установлена роль\nId: {tg_id} | User: {username} | Name: {first_name} | Role_id: {row['role_id']}"
            )
    await db.commit()


async def has_account(db: Connection, tg_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM user_accounts WHERE telegram_id = ? LIMIT 1", (tg_id,)
    ) as cursor:
        row = await cursor.fetchone()
        return row is not None


async def is_anonymous(db: Connection, tg_id: int) -> bool:
    async with db.execute(
        "SELECT is_anon FROM user_accounts WHERE telegram_id = ?", (tg_id,)
    ) as cursor:
        row = await cursor.fetchone()
        return row["is_anon"] == 1


async def get_role(db: Connection, tg_id: int) -> str:
    async with db.execute(
        "SELECT r.name AS role FROM user_roles AS ur INNER JOIN roles AS r ON r.id = ur.role_id WHERE telegram_id = ?",
        (tg_id,),
    ) as cursor:
        row = await cursor.fetchone()
        return row["role"]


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


async def is_banned(db: Connection, tg_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM bans WHERE telegram_id = ? LIMIT 1", (tg_id,)
    ) as cursor:
        return await cursor.fetchone() is not None


async def get_ban_info(db: Connection, tg_id: int) -> dict[str, str]:
    async with db.execute(
        "SELECT cause, ban_date FROM bans WHERE telegram_id = ?", (tg_id,)
    ) as cursor:
        row = await cursor.fetchone()
        return {"cause": row["cause"], "date": row["ban_date"]}

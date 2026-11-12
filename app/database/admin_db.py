import logging

from aiosqlite import Connection, Row

from app.database.exceptions import (
    AlreadyBanError,
    UnknownRoleIdError,
    UnknownTelegramIdError,
    UserNotBannedError,
)

logger = logging.getLogger(__name__)


async def change_role(db: Connection, tg_id: int, new_role: str) -> None:
    query = """
    SELECT
        u.telegram_id AS tg_id,
        u.first_name,
        u.username,
        r.name AS old_role,
        r_n.id AS new_role_id
    FROM users AS u
        LEFT JOIN user_roles AS u_r ON u.telegram_id = u_r.telegram_id
        LEFT JOIN roles AS r ON r.id = u_r.role_id
        LEFT JOIN roles AS r_n ON r_n.name = ?
    WHERE u.telegram_id = ?
    """

    async with db.execute(query, (new_role, tg_id)) as cursor:
        row = await cursor.fetchone()

    if row is None:
        raise UnknownTelegramIdError()

    if row["new_role_id"] is None:
        raise UnknownRoleIdError()

    try:
        await db.execute(
            "UPDATE user_roles SET role_id = ? WHERE telegram_id = ?",
            (row["new_role_id"], tg_id),
        )

        await db.commit()

    except Exception:
        await db.rollback()
        raise

    logger.info(
        f"Роль пользователя изменена\n"
        f"ID: {tg_id} | User: {row['username']} | "
        f"Name: {row['first_name']} | "
        f"Old role: {row['old_role']} | New role: {new_role}"
    )


async def get_users(db: Connection) -> list[Row]:
    query = """
    SELECT u.telegram_id AS tg_id, u.username, u.first_name, u.last_activity,
        ua.creation_date, r.name AS role, uan.is_anon, p.name,
        CASE WHEN b.id THEN 1 ELSE 0 END AS is_ban
    FROM users AS u
        INNER JOIN user_accounts AS ua ON ua.telegram_id = u.telegram_id
        INNER JOIN user_anon AS uan ON uan.telegram_id = u.telegram_id
        INNER JOIN user_roles AS ur ON ur.telegram_id = u.telegram_id
        INNER JOIN roles AS r ON r.id = ur.role_id
        INNER JOIN persons AS p ON p.person_id = ua.person_id
        LEFT JOIN bans AS b ON b.telegram_id = u.telegram_id
    """

    async with db.execute(query) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_comments(db: Connection) -> list[Row]:
    async with db.execute(
        "SELECT id, telegram_id AS tg_id, content, date FROM comments"
    ) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_ban_list(db: Connection) -> list[Row]:
    query = """
    SELECT p.name, u.telegram_id AS tg_id, u.username, u.first_name, b.cause, b.ban_date
    FROM bans AS b
        INNER JOIN users AS u ON u.telegram_id = b.telegram_id
        INNER JOIN user_accounts AS ua ON ua.telegram_id = b.telegram_id
        INNER JOIN persons AS p ON p.person_id = ua.person_id
    ORDER BY b.ban_date DESC
    """

    async with db.execute(query) as cursor:
        rows = await cursor.fetchall()

    return rows


async def is_banned(db: Connection, tg_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM bans WHERE telegram_id = ? LIMIT 1", (tg_id,)
    ) as cursor:
        row = await cursor.fetchone()

    return row is not None


async def ban_user(db: Connection, tg_id: int, cause: str) -> Row:
    if cause:
        query = "INSERT OR IGNORE INTO bans (telegram_id, cause) VALUES (?, ?) RETURNING cause, ban_date"
        params = (tg_id, cause)
    else:
        query = "INSERT OR IGNORE INTO bans (telegram_id) VALUES (?) RETURNING cause, ban_date"
        params = (tg_id,)

    async with db.execute(query, params) as cursor:
        row = await cursor.fetchone()

    if row is None:
        logger.warning(
            f"Не удалось забанить пользователя так как он уже в бане\nID: {tg_id}"
        )
        raise AlreadyBanError()

    await db.commit()

    logger.info(
        f"Пользователь забанен\nID: {tg_id} | Cause: {row['cause']} | Date: {row['ban_date']}"
    )

    return row


async def unban_user(db: Connection, tg_id: int) -> Row:
    async with db.execute(
        "DELETE FROM bans WHERE telegram_id = ? RETURNING cause, ban_date",
        (tg_id,),
    ) as cursor:
        row = await cursor.fetchone()

    if row is None:
        logger.warning(f"Не удалось снять бан: пользователь не забанен\nID: {tg_id}")
        raise UserNotBannedError()

    await db.commit()

    logger.info(
        f"Пользователь разбанен\nID: {tg_id} | Cause: {row['cause']} | Ban date: {row['ban_date']}"
    )

    return row


async def get_password_by_person_id(db: Connection, person_id: int) -> str | None:
    async with db.execute(
        "SELECT password FROM person_passwords WHERE person_id = ?", (person_id,)
    ) as cursor:
        row = await cursor.fetchone()

    return row["password"] if row is not None else None

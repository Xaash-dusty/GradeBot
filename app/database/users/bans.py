import logging

from aiosqlite import Connection, Row

from app.database.exceptions import AlreadyBanError, UserNotBannedError

logger = logging.getLogger(__name__)


async def is_banned(db: Connection, tg_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM bans WHERE telegram_id = ? LIMIT 1", (tg_id,)
    ) as cursor:
        row = await cursor.fetchone()

    return row is not None


async def get_ban_info(db: Connection, tg_id: int) -> Row:
    async with db.execute(
        "SELECT cause, ban_date FROM bans WHERE telegram_id = ?",
        (tg_id,),
    ) as cursor:
        row = await cursor.fetchone()

    if row is None:
        raise UserNotBannedError()

    return row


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

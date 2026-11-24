import logging
from datetime import datetime, timedelta, timezone

from aiosqlite import Connection, Row

from app.database.exceptions import CreateAccountError, UserDataNotFound

logger = logging.getLogger(__name__)


async def create_account(db: Connection, tg_id: int, person_id: int) -> None:
    query = """
    INSERT OR IGNORE INTO user_accounts (telegram_id, person_id)
    VALUES (?, ?)
    RETURNING creation_date
    """

    try:
        async with db.execute(query, (tg_id, person_id)) as cursor:
            row = await cursor.fetchone()

        if row is None:
            raise CreateAccountError()

        await db.execute("INSERT INTO user_anon (telegram_id) VALUES (?)", (tg_id,))

        await db.commit()

    except Exception:
        await db.rollback()
        raise

    logger.info(
        f"Пользователь создал аккаунт\n"
        f"ID: {tg_id} | Person_id: {person_id} | Date: {row['creation_date']}"
    )


async def has_user_account(db: Connection, tg_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM user_accounts WHERE telegram_id = ? LIMIT 1", (tg_id,)
    ) as cursor:
        row = await cursor.fetchone()

    return row is not None


async def has_person_account(db: Connection, person_id: int) -> bool:
    query = """
    SELECT ua.telegram_id, ua.person_id
    FROM user_accounts AS ua
        INNER JOIN persons AS p ON ua.person_id = p.person_id
    WHERE p.person_id = ?
    """

    async with db.execute(query, (person_id,)) as cursor:
        row = await cursor.fetchone()

    return row is not None


async def get_user_data(db: Connection, tg_id: int) -> Row:
    query = """
    SELECT p.name, uan.is_anon, uan.last_change_time, ua.creation_date AS reg_date
    FROM persons AS p
        INNER JOIN user_accounts AS ua ON ua.person_id = p.person_id
        INNER JOIN user_anon AS uan ON uan.telegram_id = ua.telegram_id
    WHERE ua.telegram_id = ?
    """
    async with db.execute(query, (tg_id,)) as cursor:
        row = await cursor.fetchone()

    if row is None:
        raise UserDataNotFound()

    return row


async def anonymize_account(db: Connection, tg_id: int) -> None:
    """
    Включает анонимность и обновляет время последнего изменения на текущее время
    Проверка на возможность изменения осуществляется в хэндлере
    """
    # TODO При неудачной смене анонимности возвращать False иначе True
    msk_tz = timezone(timedelta(hours=3))
    time_str: str = datetime.now(tz=msk_tz).strftime("%Y-%m-%d %H:%M:%S")
    async with db.execute(
        "UPDATE user_anon SET is_anon = 1, last_change_time = ? WHERE telegram_id = ?",
        (time_str, tg_id),
    ) as cursor:
        updated: bool = cursor.rowcount > 0

    await db.commit()

    if updated:
        logger.info(f"Пользователь включил анонимность\nId: {tg_id} | Time: {time_str}")
    else:
        logger.error(
            f"Пользователь не смог включить анонимность\nId: {tg_id} | Time: {time_str}"
        )


async def deanonymize_account(db: Connection, tg_id: int) -> None:
    """
    Выключает анонимность и обновляет время последнего изменения на текущее время
    Проверка на возможность изменения осуществляется в хэндлере
    """
    # TODO При неудачной смене анонимности возвращать False иначе True
    msk_tz = timezone(timedelta(hours=3))
    time_str: str = datetime.now(tz=msk_tz).strftime("%Y-%m-%d %H:%M:%S")
    async with db.execute(
        "UPDATE user_anon SET is_anon = 0, last_change_time = ? WHERE telegram_id = ?",
        (time_str, tg_id),
    ) as cursor:
        updated: bool = cursor.rowcount > 0

    await db.commit()

    if updated:
        logger.info(
            f"Пользователь выключил анонимность\nId: {tg_id} | Time: {time_str}"
        )
    else:
        logger.error(
            f"Пользователь не смог выключить анонимность\nId: {tg_id} | Time: {time_str}"
        )


async def get_users(db: Connection) -> list[Row]:
    query = """
    SELECT u.telegram_id AS tg_id, u.username, u.first_name, u.last_activity,
        r.name AS role, p.name, ua.creation_date, uan.is_anon,
        CASE WHEN b.id THEN 1 ELSE 0 END AS is_ban
    FROM users AS u
        LEFT JOIN user_accounts AS ua ON ua.telegram_id = u.telegram_id
        LEFT JOIN user_anon AS uan ON uan.telegram_id = u.telegram_id
        INNER JOIN user_roles AS ur ON ur.telegram_id = u.telegram_id
        INNER JOIN roles AS r ON r.id = ur.role_id
        LEFT JOIN persons AS p ON p.person_id = ua.person_id
        LEFT JOIN bans AS b ON b.telegram_id = u.telegram_id
    ORDER BY p.name IS NULL, u.last_activity DESC
    """

    async with db.execute(query) as cursor:
        rows = await cursor.fetchall()

    return rows

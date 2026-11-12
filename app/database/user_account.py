import logging
from datetime import datetime

from aiosqlite import Connection, Row

from app.database.exceptions import (
    CreateAccountError,
    UserDataNotFound,
    UserNotBannedError,
)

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


async def has_account(db: Connection, tg_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM user_accounts WHERE telegram_id = ? LIMIT 1", (tg_id,)
    ) as cursor:
        row = await cursor.fetchone()

    return row is not None


async def anonymize_account(db: Connection, tg_id: int) -> None:
    """
    Включает анонимность и обновляет время последнего изменения на текущее время
    Проверка на возможность изменения осуществляется в хэндлере
    """
    time_str: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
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
    time_str: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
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


async def get_role(db: Connection, tg_id: int) -> str:
    async with db.execute(
        "SELECT r.name AS role FROM user_roles AS ur INNER JOIN roles AS r ON r.id = ur.role_id WHERE telegram_id = ?",
        (tg_id,),
    ) as cursor:
        row = await cursor.fetchone()

    if row is None:
        raise UserDataNotFound()

    return row["role"]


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


async def get_person_id_by_password(db: Connection, password: str) -> int | None:
    async with db.execute(
        "SELECT person_id FROM person_passwords WHERE password = ?", (password,)
    ) as cursor:
        row = await cursor.fetchone()

    return row["person_id"] if row is not None else None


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


async def is_new_user(db: Connection, tg_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM users WHERE telegram_id = ? LIMIT 1", (tg_id,)
    ) as cursor:
        row = await cursor.fetchone()

    return row is None


async def remember_user(
    db: Connection,
    tg_id: int,
    first_name: str,
    username: str | None = None,
) -> None:

    query = """
    INSERT INTO users (telegram_id, username, first_name)
    VALUES (?, ?, ?)
    ON CONFLICT(telegram_id) DO UPDATE SET
        username = excluded.username,
        first_name = excluded.first_name,
        last_activity = datetime('now')
    RETURNING last_activity, registration_date
    """

    try:
        async with db.execute(query, (tg_id, username, first_name)) as cursor:
            role = await cursor.fetchone()

        if role["registration_date"] == role["last_activity"]:
            logger.info(
                f"Новый пользователь\n"
                f"ID: {tg_id} | User: {username} | Name: {first_name}"
            )

        async with db.execute(
            """
            INSERT OR IGNORE INTO user_roles (telegram_id)
            VALUES (?)
            RETURNING role_id
            """,
            (tg_id,),
        ) as cursor:
            role = await cursor.fetchone()

        await db.commit()

    except Exception:
        await db.rollback()
        raise

    if role is not None:
        logger.info(
            f"Пользователю установлена роль\n"
            f"ID: {tg_id} | User: {username} | "
            f"Name: {first_name} | Role_id: {role['role_id']}"
        )


async def get_ban_info(db: Connection, tg_id: int) -> Row:
    async with db.execute(
        "SELECT cause, ban_date FROM bans WHERE telegram_id = ?",
        (tg_id,),
    ) as cursor:
        row = await cursor.fetchone()

    if row is None:
        raise UserNotBannedError()

    return row


async def leave_comment(db: Connection, tg_id: int, content: str) -> bool:
    async with db.execute(
        "INSERT OR IGNORE INTO comments (telegram_id, content) VALUES (?, ?) RETURNING id",
        (tg_id, content),
    ) as cursor:
        row = await cursor.fetchone()

    if row is None:
        return False

    logger.info(
        f"Оставлен новый отзыв\nID: {tg_id} | №: {row['id']} | Content: {content}"
    )
    return True

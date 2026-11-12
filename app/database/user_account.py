import logging
from datetime import datetime

from aiosqlite import Connection

from app.database.exceptions import (
    AlreadyBanError,
    CreateAccountError,
    UnknownRoleIdError,
    UnknownTelegramIdError,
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


async def get_user_data(db: Connection, tg_id: int) -> dict[str, str | bool | None]:
    query = """
    SELECT p.name, uan.is_anon, uan.last_change_time, ua.creation_date FROM persons AS p
        INNER JOIN user_accounts AS ua ON ua.person_id = p.person_id
        INNER JOIN user_anon AS uan ON uan.telegram_id = ua.telegram_id
    WHERE ua.telegram_id = ?
    """
    async with db.execute(query, (tg_id,)) as cursor:
        r = await cursor.fetchone()

    if r is None:
        raise UserDataNotFound()

    return {
        "name": r["name"],
        "is_anon": bool(r["is_anon"]),
        "last_change_time": r["last_change_time"],
        "reg_date": r["creation_date"],
    }


async def get_person_id_by_password(db: Connection, password: str) -> int | None:
    async with db.execute(
        "SELECT person_id FROM person_passwords WHERE password = ?", (password,)
    ) as cursor:
        row = await cursor.fetchone()

    return row["person_id"] if row is not None else None


async def is_valid_person_id(db: Connection, person_id: int) -> bool:
    """Проверяем, существует ли аккаунт с таким person_id"""
    query = """
    SELECT u_a.telegram_id, u_a.person_id
    FROM user_accounts AS u_a
        INNER JOIN persons AS p ON u_a.person_id = p.person_id
    WHERE p.person_id = ?
    """

    async with db.execute(query, (person_id,)) as cursor:
        row = await cursor.fetchone()

    if row is not None:
        logger.warning(
            "При попытке создать аккаунт, такой person_id уже был привязан к другому аккаунту\n"
            f"Tg_id: {row['telegram_id']} | Person_id: {row['person_id']}"
        )

    return row is None


async def add_user(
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
    RETURNING id, last_activity, registration_date
    """

    try:
        async with db.execute(query, (tg_id, username, first_name)) as cursor:
            row = await cursor.fetchone()

        if row["registration_date"] == row["last_activity"]:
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
            row = await cursor.fetchone()

        await db.commit()

    except Exception:
        await db.rollback()
        raise

    if row is not None:
        logger.info(
            f"Пользователю установлена роль\n"
            f"ID: {tg_id} | User: {username} | "
            f"Name: {first_name} | Role_id: {row['role_id']}"
        )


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


async def ban_user(db: Connection, tg_id: int, cause: str) -> dict[str, str]:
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

    logger.info(f"Пользователь забанен\nID: {tg_id} | Cause: {row['cause']} | Date: {row["ban_date"]}")

    return {"cause": row["cause"], "ban_date": row["ban_date"]}


async def unban_user(db: Connection, tg_id: int) -> dict[str, str]:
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

    return {"cause": row["cause"], "ban_date": row["ban_date"]}


async def is_banned(db: Connection, tg_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM bans WHERE telegram_id = ? LIMIT 1", (tg_id,)
    ) as cursor:
        row = await cursor.fetchone()

    return row is not None


async def get_ban_info(db: Connection, tg_id: int) -> dict[str, str]:
    async with db.execute(
        "SELECT cause, ban_date FROM bans WHERE telegram_id = ?",
        (tg_id,),
    ) as cursor:
        row = await cursor.fetchone()

    if row is None:
        raise UserNotBannedError()

    return {
        "cause": row["cause"],
        "date": row["ban_date"],
    }

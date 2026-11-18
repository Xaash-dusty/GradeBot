import logging

from aiosqlite import Connection

logger = logging.getLogger(__name__)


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
        last_activity = datetime('now', 'localtime')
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


async def is_new_user(db: Connection, tg_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM users WHERE telegram_id = ? LIMIT 1", (tg_id,)
    ) as cursor:
        row = await cursor.fetchone()

    return row is None

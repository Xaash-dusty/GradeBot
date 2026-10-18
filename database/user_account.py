import logging

from aiosqlite import Connection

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
                f"Новый пользователь\n{tg_id = }\t{first_name = }\t{username = }"
            )

    async with db.execute(
        "INSERT OR IGNORE INTO user_roles (telegram_id) VALUES (?) RETURNING role_id",
        (tg_id,),
    ) as cursor:
        row = await cursor.fetchone()
        if row is not None:
            logger.info(
                f"Пользователю установлена новая роль\n{tg_id = }\t{first_name = }\t{username = }\t{row['role_id'] = }"
            )
    await db.commit()


async def get_account_status(db: Connection, tg_id: int) -> str:
    async with db.execute(
        "SELECT is_active FROM user_accounts WHERE telegram_id = ? LIMIT 1", (tg_id,)
    ) as cursor:
        row = await cursor.fetchone()
        if row is None:
            return "None"
        return "active" if row["is_active"] == 1 else "inactive"


async def get_role(db: Connection, tg_id: int) -> str:
    async with db.execute(
        "SELECT r.name AS role FROM user_roles AS ur INNER JOIN roles AS r ON r.id = ur.role_id WHERE telegram_id = ?",
        (tg_id,),
    ) as cursor:
        row = await cursor.fetchone()
        return row["role"]


async def is_anonymous(db: Connection, tg_id: int) -> bool:
    async with db.execute(
        "SELECT is_anon FROM user_accounts WHERE telegram_id = ?", (tg_id,)
    ) as cursor:
        row = await cursor.fetchone()
        return row["is_anon"] == 1


async def is_banned(db: Connection, tg_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM bans WHERE telegram_id = ? LIMIT 1", (tg_id,)
    ) as cursor:
        return await cursor.fetchone() is not None

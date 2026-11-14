import logging

from aiosqlite import Connection

from app.database.exceptions import (
    UnknownRoleIdError,
    UnknownTelegramIdError,
    UserDataNotFound,
)

logger = logging.getLogger(__name__)


async def get_role(db: Connection, tg_id: int) -> str:
    async with db.execute(
        "SELECT r.name AS role FROM user_roles AS ur INNER JOIN roles AS r ON r.id = ur.role_id WHERE telegram_id = ?",
        (tg_id,),
    ) as cursor:
        row = await cursor.fetchone()

    if row is None:
        raise UserDataNotFound()

    return row["role"]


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

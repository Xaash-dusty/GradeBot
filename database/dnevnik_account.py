import logging

from aiosqlite import Connection

from database.exceptions import CreateAccountError

logger = logging.getLogger(__name__)


async def create_account(db: Connection, tg_id: int, person_id: int) -> None:
    async with db.execute(
        "INSERT OR IGNORE INTO user_accounts (telegram_id, person_id) VALUES (?, ?)"
        "RETURNING creation_date",
        (tg_id, person_id),
    ) as cursor:
        row = await cursor.fetchone()
        await db.commit()
        if row is None:
            logger.error(
                "Пользователь не смог создать аккаунт по неизвестной причине\n"
                f"Id: {tg_id} | Person_id: {person_id}"
            )
            raise CreateAccountError()

        logger.info(
            f"Пользователь создал аккаунт\nId: {tg_id} | Person_id: {person_id} | Date: {row['creation_date']}"
        )


async def anonymize_account(db: Connection, tg_id: int) -> None:
    async with db.execute(
        "UPDATE user_accounts SET is_anon = 1 WHERE telegram_id = ? RETURNING person_id",
        (tg_id,),
    ) as cursor:
        row = await cursor.fetchone()
        await db.commit()
        logger.info(
            f"Пользователь включил анонимность\nId: {tg_id} | Person_id: {row['person_id']}"
        )


async def deanonymize_account(db: Connection, tg_id: int) -> None:
    async with db.execute(
        "UPDATE user_accounts SET is_anon = 0 WHERE telegram_id = ? RETURNING person_id",
        (tg_id,),
    ) as cursor:
        row = await cursor.fetchone()
        await db.commit()
        logger.info(
            f"Пользователь отключил анонимность\nId: {tg_id} | Person_id: {row['person_id']}"
        )


async def get_person_id_by_password(db: Connection, password: str) -> int | None:
    async with db.execute(
        "SELECT person_id FROM person_passwords WHERE password = ?", (password,)
    ) as cursor:
        row = await cursor.fetchone()
        return row["person_id"] if row is not None else None


async def is_valid_person_id(db: Connection, person_id: int) -> bool:
    """Проверяем, есть ли уже аккаунт с таким person_id"""
    query = """SELECT u_a.telegram_id, u_a.person_id
        FROM user_accounts AS u_a
            INNER JOIN persons AS p ON u_a.person_id = p.person_id
        WHERE p.person_id = ?"""
    async with db.execute(query, (person_id,)) as cursor:
        row = await cursor.fetchone()
        if row is not None and row["telegram_id"] is not None:
            logger.warning(
                "При попытке создать аккаунт, такой person_id уже был привязан к другому аккаунту\n"
                f"Tg_id: {row['telegram_id']} | Person_id: {row['person_id']}"
            )
        return row is None

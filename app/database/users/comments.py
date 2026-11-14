import logging

from aiosqlite import Connection, Row

logger = logging.getLogger(__name__)


async def get_comments(db: Connection) -> list[Row]:
    async with db.execute(
        "SELECT id, telegram_id AS tg_id, content, date FROM comments"
    ) as cursor:
        rows = await cursor.fetchall()

    return rows


async def leave_comment(db: Connection, tg_id: int, content: str) -> bool:
    async with db.execute(
        "INSERT OR IGNORE INTO comments (telegram_id, content) VALUES (?, ?) RETURNING id",
        (tg_id, content),
    ) as cursor:
        row = await cursor.fetchone()

    await db.commit()

    if row is None:
        return False

    logger.info(
        f"Оставлен новый отзыв\nID: {tg_id} | №: {row['id']} | Content: {content}"
    )
    return True

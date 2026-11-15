import logging

from aiosqlite import Connection, Row

logger = logging.getLogger(__name__)


async def has_user_comments(db: Connection, tg_id: int):
    async with db.execute(
        "SELECT 1 FROM comments WHERE telegram_id = ? LIMIT 1", (tg_id,)
    ) as cursor:
        row = await cursor.fetchone()

    return row is not None


async def get_comments(db: Connection, tg_id: int | None = None) -> list[Row]:
    if tg_id is None:
        query = "SELECT id, telegram_id AS tg_id, content, date FROM comments ORDER BY date DESC"
        params = ()
    else:
        query = "SELECT id, content, date FROM comments WHERE telegram_id = ? ORDER BY date DESC"
        params = (tg_id,)

    async with db.execute(query, params) as cursor:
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


async def delete_any_comment(db: Connection, comment_id: int) -> Row | None:
    async with db.execute(
        "DELETE FROM comments WHERE id = ? RETURNING telegram_id AS tg_id, content, date",
        (comment_id,),
    ) as cursor:
        row = await cursor.fetchone()

    return row


async def delete_own_comment(db: Connection, comment_id: int, tg_id: int) -> Row | None:
    async with db.execute(
        "DELETE FROM comments WHERE id = ? AND telegram_id = ? RETURNING content, date",
        (comment_id, tg_id),
    ) as cursor:
        row = await cursor.fetchone()

    return row

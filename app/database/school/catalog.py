import logging

from aiosqlite import Connection, Row

from app.config import EXCLUDED_SUBJECT_IDS

logger = logging.getLogger(__name__)

if not EXCLUDED_SUBJECT_IDS:
    excluded_ids = []
    logger.warning("EXCLUDED_SUBJECT_IDS is not set, no subjects will be excluded")
else:
    excluded_ids = [
        id_str.strip()
        for id_str in str(EXCLUDED_SUBJECT_IDS).split(",")
        if id_str.strip()
    ]


async def get_subjects(db: Connection) -> list[Row]:
    if not excluded_ids:
        query = "SELECT name AS subject FROM subjects"
        params = ()
    else:
        placeholders = ", ".join(["?"] * len(excluded_ids))
        query = f"SELECT name AS subject FROM subjects WHERE subject_id NOT IN ({placeholders})"
        params = tuple(excluded_ids)
    async with db.execute(query, params) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_persons(db: Connection) -> list[Row]:
    async with db.execute("SELECT name, person_id FROM persons") as cursor:
        rows = await cursor.fetchall()

    return rows


async def subject_exists(db: Connection, subject: str) -> bool:
    async with db.execute(
        "SELECT 1 FROM subjects AS s WHERE PY_LOWER(s.name) = ? LIMIT 1", (subject.lower(),)
    ) as cursor:
        row = await cursor.fetchone()

    return row is not None


async def person_exists(db: Connection, person_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM persons WHERE person_id = ? LIMIT 1", (person_id,)
    ) as cursor:
        row = await cursor.fetchone()

    return row is not None

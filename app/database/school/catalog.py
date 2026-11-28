import logging
from dataclasses import dataclass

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


async def get_subject_by_id(db: Connection, subject_id: int) -> str | None:
    query = "SELECT name FROM subjects WHERE subject_id = ? LIMIT 1"
    async with db.execute(query, (subject_id,)) as cursor:
        row = await cursor.fetchone()

    return row["name"] if row else None


async def get_canonical_subject_row(db: Connection, subject: str) -> Row | None:
    if not excluded_ids:
        query = (
            "SELECT subject_id, name FROM subjects "
            "WHERE PY_LOWER(name) || ' ' LIKE ? || ' %' LIMIT 1"
        )
        params = (subject.strip().lower(),)
    else:
        placeholders = ", ".join(["?"] * len(excluded_ids))
        query = (
            f"SELECT subject_id, name FROM subjects "
            f"WHERE subject_id NOT IN ({placeholders}) "
            f"AND PY_LOWER(name) || ' ' LIKE ? || ' %' LIMIT 1"
        )
        params = (*excluded_ids, subject.strip().lower())

    async with db.execute(query, params) as cursor:
        return await cursor.fetchone()


async def get_persons(db: Connection) -> list[Row]:
    async with db.execute("SELECT name, person_id FROM persons") as cursor:
        rows = await cursor.fetchall()

    return rows


async def person_exists(db: Connection, person_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM persons WHERE person_id = ? LIMIT 1", (person_id,)
    ) as cursor:
        row = await cursor.fetchone()

    return row is not None


@dataclass(slots=True)
class MarkNotification:
    telegram_id: int
    student_name: str
    subject: str
    subject_id: int
    work_type: str
    value: int
    weight: int
    lesson_date: str | None
    old_value: int | None = None


async def get_marks_notification_info(
    db: Connection, mark_ids: list[int], old_values: dict[int, int] | None = None
) -> list[MarkNotification]:
    if not mark_ids:
        return []

    placeholders = ", ".join("?" for _ in mark_ids)
    query = f"""
    SELECT 
        m.mark_id,
        ua.telegram_id,
        p.name AS student_name,
        s.name AS subject,
        s.subject_id,
        wt.title AS work_type,
        m.value,
        wt.weight,
        l.date AS lesson_date
    FROM marks AS m
        INNER JOIN user_accounts AS ua ON ua.person_id = m.person_id
        INNER JOIN persons AS p ON p.person_id = m.person_id
        INNER JOIN works AS w ON w.work_id = m.work_id
        INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
        INNER JOIN subjects AS s ON l.subject_id = s.subject_id
        INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
    WHERE m.mark_id IN ({placeholders})
    """

    async with db.execute(query, mark_ids) as cursor:
        rows = await cursor.fetchall()

    old_map: dict[int, int] = old_values or {}
    return [
        MarkNotification(
            telegram_id=row["telegram_id"],
            student_name=row["student_name"],
            subject=row["subject"],
            subject_id=row["subject_id"],
            work_type=row["work_type"],
            value=row["value"],
            weight=row["weight"],
            lesson_date=row["lesson_date"],
            old_value=old_map.get(row["mark_id"]),
        )
        for row in rows
    ]

import logging
from dataclasses import dataclass

from aiosqlite import Connection

from app.config import EXCLUDED_SUBJECT_IDS
from app.database.school.catalog import MarkNotification, get_marks_notification_info

logger = logging.getLogger(__name__)

if not EXCLUDED_SUBJECT_IDS:
    excluded_ids = []
    logger.warning("EXCLUDED_SUBJECT_IDS is not set, no subjects will be excluded")
else:
    excluded_ids: list[int] = [
        int(id_str.strip())
        for id_str in str(EXCLUDED_SUBJECT_IDS).split(",")
        if id_str.strip()
    ]


async def update_persons(
    db: Connection, persons: list[tuple[int, int, str, str]]
) -> None:
    query = "INSERT OR IGNORE INTO persons (person_id, user_id, name, sex) VALUES (?, ?, ?, ?)"
    await db.executemany(query, persons)
    await db.commit()


async def update_person_groups(
    db: Connection, person_groups: list[tuple[int, int]]
) -> None:
    query = "INSERT OR IGNORE INTO person_groups (group_id, person_id) VALUES (?, ?)"
    await db.executemany(query, person_groups)
    await db.commit()


async def update_subjects(db: Connection, subjects: list[tuple[int, str]]) -> None:
    filtered_subjects: list[tuple[int, str]] = [
        s for s in subjects if s[0] not in excluded_ids
    ]
    query = "INSERT OR IGNORE INTO subjects (subject_id, name) VALUES (?, ?)"
    await db.executemany(query, filtered_subjects)
    await db.commit()


async def update_lessons(
    db: Connection, lessons: list[tuple[int, int, int, str, str]]
) -> None:
    query = """
    INSERT INTO lessons (lesson_id, subject_id, group_id, title, date) VALUES (?, ?, ?, ?, ?)
    ON CONFLICT (lesson_id) DO UPDATE SET 
        subject_id = excluded.subject_id,
        group_id = excluded.group_id,
        title = excluded.title,
        date = excluded.date
    WHERE lessons.title IS NOT excluded.title 
        OR lessons.date IS NOT excluded.date 
        OR lessons.subject_id IS NOT excluded.subject_id
        OR lessons.group_id IS NOT excluded.group_id
    """

    await db.executemany(query, lessons)
    await db.commit()


async def update_work_types(
    db: Connection, work_types: list[tuple[int, str, str, int]]
) -> None:
    query = """
    INSERT INTO work_types (work_type_id, kind, title, weight) VALUES (?, ?, ?, ?)
    ON CONFLICT (work_type_id) DO UPDATE SET 
        kind = excluded.kind,
        title = excluded.title,
        weight = excluded.weight
    WHERE work_types.kind IS NOT excluded.kind 
        OR work_types.title IS NOT excluded.title 
        OR work_types.weight IS NOT excluded.weight
    """
    await db.executemany(query, work_types)
    await db.commit()


async def update_works(db: Connection, works: list[tuple[int, int, int]]) -> None:
    query = """
    INSERT INTO works (work_id, lesson_id, type_id) VALUES (?, ?, ?)
    ON CONFLICT (work_id) DO UPDATE SET 
        lesson_id = excluded.lesson_id,
        type_id = excluded.type_id
    WHERE works.lesson_id IS NOT excluded.lesson_id 
        OR works.type_id IS NOT excluded.type_id
    """
    await db.executemany(query, works)
    await db.commit()


async def update_homeworks(db: Connection, homeworks: list[tuple[int, str]]) -> None:
    query = """
    INSERT INTO homeworks (work_id, content) VALUES (?, ?)
    ON CONFLICT (work_id) DO UPDATE SET
        content = excluded.content
    WHERE homeworks.content IS NOT excluded.content
    """
    await db.executemany(query, homeworks)
    await db.commit()


@dataclass(slots=True)
class UpdateMarksResult:
    upserted: list[MarkNotification]
    deleted: list[MarkNotification]
    is_aborted: bool = False


async def _delete_irrelevant_marks(
    db: Connection, actual_ids: list[tuple[int]]
) -> list[MarkNotification]:
    await db.execute(
        "CREATE TEMP TABLE IF NOT EXISTS temp_mark_ids (mark_id INTEGER PRIMARY KEY)"
    )
    await db.execute("DELETE FROM temp_mark_ids")
    await db.executemany("INSERT INTO temp_mark_ids (mark_id) VALUES (?)", actual_ids)

    async with db.execute("""
        SELECT mark_id FROM marks 
        WHERE mark_id NOT IN (SELECT mark_id FROM temp_mark_ids)
    """) as cursor:
        deleted_ids: list[int] = [row["mark_id"] for row in await cursor.fetchall()]

    deleted_notifications: list[MarkNotification] = await get_marks_notification_info(
        db=db, mark_ids=deleted_ids
    )

    if deleted_ids:
        await db.execute("""
            DELETE FROM marks 
            WHERE mark_id NOT IN (SELECT mark_id FROM temp_mark_ids)
        """)

    await db.execute("DROP TABLE temp_mark_ids")
    return deleted_notifications


async def update_marks(
    db: Connection, marks: list[tuple[int, int, int, int]]
) -> UpdateMarksResult:
    if not marks:
        return UpdateMarksResult(upserted=[], deleted=[], is_aborted=True)

    async with db.execute("SELECT mark_id, value FROM marks") as cursor:
        old_values: dict[int, int] = {
            row["mark_id"]: row["value"] for row in await cursor.fetchall()
        }

    actual_ids: list[tuple[int]] = [(m[0],) for m in marks]
    deleted_notifications = await _delete_irrelevant_marks(db=db, actual_ids=actual_ids)

    upsert_query = """
    INSERT INTO marks (mark_id, person_id, work_id, value) VALUES (?, ?, ?, ?)
    ON CONFLICT (mark_id) DO UPDATE SET 
        work_id = excluded.work_id,
        value = excluded.value
    WHERE marks.work_id IS NOT excluded.work_id 
        OR marks.value IS NOT excluded.value
    RETURNING mark_id
    """

    changed_mark_ids: list[int] = []
    for mark in marks:
        async with db.execute(upsert_query, mark) as cursor:
            row = await cursor.fetchone()
            if row is not None:
                changed_mark_ids.append(row["mark_id"])

    upserted_notifications: list[MarkNotification] = await get_marks_notification_info(
        db=db, mark_ids=changed_mark_ids, old_values=old_values
    )

    await db.commit()
    return UpdateMarksResult(
        upserted=upserted_notifications,
        deleted=deleted_notifications,
    )

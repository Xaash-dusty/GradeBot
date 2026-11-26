import logging

from aiosqlite import Connection, Row

from app.config import EXCLUDED_SUBJECT_IDS

logger = logging.getLogger(__name__)

if not EXCLUDED_SUBJECT_IDS:
    excluded_ids = []
    logger.warning("EXCLUDED_SUBJECT_IDS is not set, no subjects will be excluded")
else:
    excluded_ids: list[str] = [
        id_str.strip()
        for id_str in str(EXCLUDED_SUBJECT_IDS).split(",")
        if id_str.strip()
    ]


async def get_user_marks(db: Connection, tg_id: int) -> list[Row]:
    placeholders: list[str] | None = (
        ", ".join(["?"] * len(excluded_ids)) if excluded_ids else None
    )

    query = f"""
        SELECT 
            s.name AS subject, 
            GROUP_CONCAT(m.value, ' ' ORDER BY l.date, m.mark_id) AS marks,
            SUM(m.value * wt.weight) * 1.0 / SUM(CASE WHEN m.value THEN wt.weight END) AS wa_score
        FROM subjects AS s
            LEFT JOIN lessons AS l ON l.subject_id = s.subject_id
            LEFT JOIN works AS w ON w.lesson_id = l.lesson_id
            LEFT JOIN work_types AS wt ON wt.work_type_id = w.type_id
            LEFT JOIN marks AS m ON m.work_id = w.work_id 
                AND m.person_id = (
                    SELECT person_id 
                    FROM user_accounts 
                    WHERE telegram_id = ? 
                    LIMIT 1
                )
        GROUP BY s.subject_id, s.name
        {f"HAVING s.subject_id NOT IN ({placeholders})" if placeholders else ""}
        ORDER BY s.name
        """
    async with db.execute(query, (tg_id, *excluded_ids)) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_user_subject_marks(db: Connection, tg_id: int, subject: str) -> list[Row]:
    query = """
        SELECT 
            s.name AS subject, 
            m.value AS mark, 
            wt.weight AS weight,
            wt.title AS type, 
            l.title AS title, 
            l.date AS date
        FROM marks AS m
            INNER JOIN user_accounts AS ua ON ua.person_id = m.person_id
            INNER JOIN works AS w ON w.work_id = m.work_id
            INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
            INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
            INNER JOIN subjects AS s ON s.subject_id = l.subject_id
        WHERE ua.telegram_id = ? AND PY_LOWER(s.name) = ?
        ORDER BY l.date DESC, m.mark_id DESC
    """
    async with db.execute(query, (tg_id, subject.lower())) as cursor:
        return await cursor.fetchall()


async def get_user_final(db: Connection, tg_id: int) -> list[Row]:
    placeholders: list[str] | None = (
        ", ".join(["?"] * len(excluded_ids)) if excluded_ids else None
    )

    query = f"""
    WITH my_marks AS (
        SELECT l.subject_id, COUNT(*) AS quantity, AVG(m.value) AS avg_score,
            SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) AS wa_score
        FROM marks AS m
            INNER JOIN works AS w ON w.work_id = m.work_id
            INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
            INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
            INNER JOIN user_accounts AS ua ON ua.person_id = m.person_id
        WHERE ua.telegram_id = ?
        GROUP BY l.subject_id
    )
    SELECT s.name AS subject, quantity, avg_score, wa_score
    FROM subjects AS s
        LEFT JOIN my_marks AS mm ON mm.subject_id = s.subject_id
    {f"WHERE s.subject_id NOT IN ({placeholders})" if placeholders else ""}
    ORDER BY s.name
    """

    async with db.execute(query, (tg_id, *excluded_ids)) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_class_marks(db: Connection) -> list[Row]:
    query = """
        WITH anon_order AS (
            SELECT
                p.person_id,
                RANDOM() AS ro
            FROM persons AS p
                INNER JOIN user_accounts AS ua ON ua.person_id = p.person_id
                INNER JOIN user_anon AS uan ON uan.telegram_id = ua.telegram_id
            WHERE uan.is_anon = 1
        )
        SELECT
            CASE uan.is_anon
                WHEN 0 THEN p.name
                ELSE 'Аноним'
            END AS name,
            p.person_id,
            ua.telegram_id AS tg_id,
            s.name AS subject,
            SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) AS wa_score
        FROM marks AS m
            INNER JOIN persons AS p ON p.person_id = m.person_id
            INNER JOIN works AS w ON w.work_id = m.work_id
            INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
            INNER JOIN subjects AS s ON s.subject_id = l.subject_id
            INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
            INNER JOIN user_accounts AS ua ON ua.person_id = p.person_id
            INNER JOIN user_anon AS uan ON uan.telegram_id = ua.telegram_id
            LEFT JOIN anon_order AS ao ON ao.person_id = p.person_id
        GROUP BY p.person_id, s.subject_id
        ORDER BY 
            CASE WHEN uan.is_anon = 0 THEN 0 ELSE 1 END,
            CASE WHEN uan.is_anon = 0 THEN p.person_id ELSE ro END,
            subject
        """
    async with db.execute(query) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_class_subject_marks(db: Connection, subject: str) -> list[Row]:
    query = """
        SELECT
            CASE uan.is_anon
                WHEN 0 THEN p.name
                ELSE 'Аноним'
            END AS name,
            uan.is_anon AS is_anon,
            GROUP_CONCAT(m.value, ' ' ORDER BY l.date, m.mark_id) AS marks,
            SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) AS wa_score,
            SUM(m.value * wt.weight) AS weighted_sum,
            SUM(wt.weight) AS total_weight
        FROM marks AS m
            INNER JOIN persons AS p ON p.person_id = m.person_id
            INNER JOIN works AS w ON w.work_id = m.work_id
            INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
            INNER JOIN subjects AS s ON s.subject_id = l.subject_id
            INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
            INNER JOIN user_accounts AS ua ON ua.person_id = p.person_id
            INNER JOIN user_anon AS uan ON uan.telegram_id = ua.telegram_id
        WHERE PY_LOWER(s.name) = ?
        GROUP BY p.person_id
        ORDER BY 
            uan.is_anon ASC,
            CASE WHEN uan.is_anon = 0 THEN p.person_id END ASC,
            CASE WHEN uan.is_anon = 1 THEN RANDOM() END
    """
    async with db.execute(query, (subject.lower(),)) as cursor:
        return await cursor.fetchall()


async def get_class_final(db: Connection, tg_id: int) -> list[Row]:
    """Сравнивает личный балл со средним по всем оценкам класса."""
    placeholders: list[str] | None = (
        ", ".join(["?"] * len(excluded_ids)) if excluded_ids else None
    )

    query = f"""
    WITH class_marks AS (
        SELECT
            s.subject_id,
            s.name AS subject,
            SUM(m.value * wt.weight) * 1.0
                / SUM(CASE WHEN m.value IS NOT NULL THEN wt.weight END) AS class_avg
        FROM subjects AS s
            LEFT JOIN lessons AS l ON l.subject_id = s.subject_id
            LEFT JOIN works AS w ON w.lesson_id = l.lesson_id
            LEFT JOIN work_types AS wt ON wt.work_type_id = w.type_id
            LEFT JOIN marks AS m ON m.work_id = w.work_id
        GROUP BY s.subject_id, s.name
    ), my_marks AS (
        SELECT
            l.subject_id,
            SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) AS my_avg
        FROM marks AS m
            INNER JOIN user_accounts AS ua ON ua.person_id = m.person_id
            INNER JOIN works AS w ON w.work_id = m.work_id
            INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
            INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
        WHERE ua.telegram_id = ?
        GROUP BY l.subject_id
    )
    SELECT cm.subject, cm.class_avg, mm.my_avg
    FROM class_marks AS cm
        LEFT JOIN my_marks AS mm ON mm.subject_id = cm.subject_id
    {f"WHERE cm.subject_id NOT IN ({placeholders})" if placeholders else ""}
    ORDER BY cm.subject
    """

    async with db.execute(query, (tg_id, *excluded_ids)) as cursor:
        rows = await cursor.fetchall()

    return rows

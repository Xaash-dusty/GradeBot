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


async def is_subject_exists(db: Connection, subject: str) -> bool:
    async with db.execute(
        "SELECT 1 FROM subjects AS s WHERE s.name = ? LIMIT 1", (subject,)
    ) as cursor:
        row = await cursor.fetchone()

    return row is not None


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


async def is_person_exists(db: Connection, person_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM persons WHERE person_id = ? LIMIT 1", (person_id,)
    ) as cursor:
        row = await cursor.fetchone()

    return row is not None


async def get_persons(db: Connection) -> list[Row]:
    async with db.execute("SELECT name, person_id FROM persons") as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_user_marks(db: Connection, tg_id: int) -> list[Row]:
    # TODO: Переписать запрос с правильным получением оценок. Форматирование будет в хэндлере
    query = """
        SELECT s.name AS subject, GROUP_CONCAT(m.value, ' ' ORDER BY l.date, m.mark_id) AS marks,
            SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) AS wa_score
        FROM marks AS m
            INNER JOIN user_accounts AS ua ON ua.person_id = m.person_id
            INNER JOIN works AS w ON w.work_id = m.work_id
            INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
            INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
            INNER JOIN subjects AS s ON s.subject_id = l.subject_id
        WHERE ua.telegram_id = ?
        GROUP BY s.subject_id
        ORDER BY s.name
        """
    async with db.execute(query, (tg_id,)) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_user_subject_marks(db: Connection, tg_id: int, subject: str) -> list[Row]:
    query = """
        SELECT s.name AS subject, m.value AS mark, wt.weight AS weight,
            wt.title AS type, l.title AS title, l.date AS date
        FROM marks AS m
            INNER JOIN user_accounts AS ua ON ua.person_id = m.person_id
            INNER JOIN works AS w ON w.work_id = m.work_id
            INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
            INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
            INNER JOIN subjects AS s ON s.subject_id = l.subject_id
        WHERE ua.telegram_id = ? AND subject = ?
        ORDER BY date
        """
    async with db.execute(query, (tg_id, subject)) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_user_period_works(db: Connection, tg_id: int, period: int) -> list[Row]:
    query = """
        SELECT s.name AS subject, m.value AS mark, wt.weight AS weight,
            wt.title AS type, l.title AS title, l.date AS date
        FROM marks AS m
            INNER JOIN user_accounts AS ua ON ua.person_id = m.person_id
            INNER JOIN works AS w ON w.work_id = m.work_id
            INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
            INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
            INNER JOIN subjects AS s ON s.subject_id = l.subject_id
        WHERE ua.telegram_id = ? AND datetime(l.date) > datetime('now', '-' || ? || ' days')
        ORDER BY date DESC
        LIMIT 20
        """
    async with db.execute(query, (tg_id, period)) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_user_controls(db: Connection, tg_id: int) -> list[Row]:
    query = """
        SELECT s.name AS subject, m.value AS mark, wt.weight AS weight,
            wt.title AS type, l.title AS title, l.date AS date
        FROM marks AS m
            INNER JOIN user_accounts AS ua ON ua.person_id = m.person_id
            INNER JOIN works AS w ON w.work_id = m.work_id
            INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
            INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
            INNER JOIN subjects AS s ON s.subject_id = l.subject_id
        WHERE ua.telegram_id = ?
            AND datetime(l.date) > datetime('now', '-14 days')
            AND wt.weight > 1
        ORDER BY date DESC
        LIMIT 10
        """
    async with db.execute(query, (tg_id,)) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_user_final(db: Connection, tg_id: int) -> list[Row]:
    if not excluded_ids:
        query = """
        WITH my_marks AS (
            SELECT l.subject_id, AVG(m.value) AS avg_score,
                SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) AS wa_score
            FROM marks AS m
                INNER JOIN works AS w ON w.work_id = m.work_id
                INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
                INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
                INNER JOIN user_accounts AS ua ON ua.person_id = m.person_id
            WHERE ua.telegram_id = ?
            GROUP BY l.subject_id
        )
        SELECT s.name AS subject, avg_score, wa_score FROM subjects AS s
            LEFT JOIN my_marks AS mm ON mm.subject_id = s.subject_id
        ORDER BY s.name
        """
        params = ()
    else:
        placeholders = ", ".join(["?"] * len(excluded_ids))
        query = f"""
        WITH my_marks AS (
            SELECT l.subject_id, AVG(m.value) AS avg_score,
                SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) AS wa_score
            FROM marks AS m
                INNER JOIN works AS w ON w.work_id = m.work_id
                INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
                INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
                INNER JOIN user_accounts AS ua ON ua.person_id = m.person_id
            WHERE ua.telegram_id = ?
            GROUP BY l.subject_id
        )
        SELECT s.name AS subject, avg_score, wa_score FROM subjects AS s
            LEFT JOIN my_marks AS mm ON mm.subject_id = s.subject_id
        WHERE s.subject_id NOT IN ({placeholders})
        ORDER BY s.name
        """
        params = tuple(excluded_ids)
    async with db.execute(query, (tg_id, *params)) as cursor:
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
            GROUP_CONCAT(m.value, ' ' ORDER BY l.date, m.mark_id) AS marks,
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
        WHERE s.name = ?
        GROUP BY p.person_id
        ORDER BY 
            CASE WHEN uan.is_anon = 0 THEN 0 ELSE 1 END,
            CASE WHEN uan.is_anon = 0 THEN p.person_id ELSE ro END
        """
    async with db.execute(query, (subject,)) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_class_period_works(db: Connection, period: int) -> list[Row]:
    query = """
        SELECT 
            l.date,
            wt.weight,
            s.name AS subject,
            COUNT(*) AS c_marks,
            SUM(m.value = 5) AS c_fives,
            SUM(m.value = 4) AS c_fours,
            SUM(m.value = 3) AS c_threes,
            SUM(m.value = 2) AS c_twos,
            SUM(m.value = 1) AS c_ones,
            SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) AS wa_score
        FROM marks AS m
            INNER JOIN works AS w ON w.work_id = m.work_id
            INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
            INNER JOIN subjects AS s ON s.subject_id = l.subject_id
            INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
        GROUP BY w.work_id
        HAVING c_marks > 5 AND datetime(l.date) > datetime('now', '-' || ? || ' days')
        ORDER BY l.date DESC, w.work_id
        LIMIT 10
        """
    async with db.execute(query, (period,)) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_class_controls(db: Connection) -> list[Row]:
    query = """
        SELECT 
            l.date,
            wt.weight,
            s.name AS subject,
            COUNT(*) AS c_marks,
            SUM(m.value = 5) AS c_fives,
            SUM(m.value = 4) AS c_fours,
            SUM(m.value = 3) AS c_threes,
            SUM(m.value = 2) AS c_twos,
            SUM(m.value = 1) AS c_ones,
            SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) AS wa_score
        FROM marks AS m
            INNER JOIN works AS w ON w.work_id = m.work_id
            INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
            INNER JOIN subjects AS s ON s.subject_id = l.subject_id
            INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
        GROUP BY w.work_id
        HAVING c_marks > 5 AND wt.weight > 1 AND datetime(l.date) > datetime('now', '-14 days')
        ORDER BY l.date DESC, w.work_id
        LIMIT 7
        """
    async with db.execute(query) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_class_final(db: Connection, tg_id: int) -> list[Row]:
    if not excluded_ids:
        query = """
        WITH students_avgs AS (
            SELECT m.person_id, ua.telegram_id AS tg_id, s.subject_id, s.name AS subject,
                SUM(m.value * wt.weight) * 1.0 / SUM(CASE WHEN m.value THEN wt.weight END) AS avg_mark
            FROM subjects AS s
                LEFT JOIN lessons AS l ON l.subject_id = s.subject_id
                LEFT JOIN works AS w ON w.lesson_id = l.lesson_id
                LEFT JOIN work_types AS wt ON wt.work_type_id = w.type_id
                LEFT JOIN marks AS m ON m.work_id = w.work_id
                LEFT JOIN user_accounts AS ua ON ua.person_id = m.person_id
            GROUP BY m.person_id, s.subject_id
            )
        SELECT subject, AVG(avg_mark) AS class_avg, MAX(CASE WHEN tg_id = ? THEN avg_mark END) AS my_avg
        FROM students_avgs
        GROUP BY subject_id
        ORDER BY subject
        """
        params = ()
    else:
        placeholders = ", ".join(["?"] * len(excluded_ids))
        query = f"""
        WITH students_avgs AS (
            SELECT m.person_id, ua.telegram_id AS tg_id, s.subject_id, s.name AS subject,
                SUM(m.value * wt.weight) * 1.0 / SUM(CASE WHEN m.value THEN wt.weight END) AS avg_mark
            FROM subjects AS s
                LEFT JOIN lessons AS l ON l.subject_id = s.subject_id
                LEFT JOIN works AS w ON w.lesson_id = l.lesson_id
                LEFT JOIN work_types AS wt ON wt.work_type_id = w.type_id
                LEFT JOIN marks AS m ON m.work_id = w.work_id
                LEFT JOIN user_accounts AS ua ON ua.person_id = m.person_id
            GROUP BY m.person_id, s.subject_id
            )
        SELECT subject, AVG(avg_mark) AS class_avg, MAX(CASE WHEN tg_id = ? THEN avg_mark END) AS my_avg
        FROM students_avgs
        GROUP BY subject_id
        HAVING subject_id NOT IN ({placeholders})
        ORDER BY subject        
        """
        params = tuple(excluded_ids)
    async with db.execute(query, (tg_id, *params)) as cursor:
        rows = await cursor.fetchall()

    return rows

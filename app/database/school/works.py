from aiosqlite import Connection, Row

from app.config import EXCLUDED_SUBJECT_IDS

EXCLUDED_IDS: str = EXCLUDED_SUBJECT_IDS or "000"


async def get_personal_works(
    db: Connection, tg_id: int, is_controls: bool = False
) -> list[Row]:
    query = f"""
    SELECT s.name AS subject, m.value AS mark, wt.weight AS weight,
        wt.title AS type, l.title AS title, l.date AS date
    FROM marks AS m
        INNER JOIN user_accounts AS ua ON ua.person_id = m.person_id
        INNER JOIN works AS w ON w.work_id = m.work_id
        INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
        INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
        INNER JOIN subjects AS s ON s.subject_id = l.subject_id
    WHERE ua.telegram_id = ? {"AND wt.weight > 1" if is_controls else ""}
        AND s.subject_id NOT IN ({EXCLUDED_IDS})
    ORDER BY date DESC
    LIMIT {"10" if is_controls else "28"}
    """
    async with db.execute(query, (tg_id,)) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_class_works(db: Connection, is_controls: bool) -> list[Row]:
    query = f"""
    SELECT wt.title AS type, l.title AS title, l.date, wt.weight, s.name AS subject,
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
    WHERE s.subject_id NOT IN ({EXCLUDED_IDS})
    GROUP BY w.work_id
    HAVING c_marks > 5 {"AND wt.weight > 1" if is_controls else ""}
    ORDER BY l.date DESC
    LIMIT {"10" if is_controls else "20"}
    """
    async with db.execute(query) as cursor:
        rows = await cursor.fetchall()

    return rows


async def get_homeworks(db: Connection, tg_id: int) -> list[Row]:
    query = f"""
    WITH own_groups AS (
        SELECT group_id
        FROM person_groups AS pg
            INNER JOIN user_accounts AS ua ON ua.person_id = pg.person_id
        WHERE ua.telegram_id = ?
    ), raw_hw AS (
        SELECT h.content, l.lesson_id
        FROM lessons AS l
            INNER JOIN works AS w ON w.lesson_id = l.lesson_id
            INNER JOIN homeworks AS h ON h.work_id = w.work_id
    )
    SELECT s.name AS subject, l.date, COALESCE(rh.content, 'не написано') AS homework
    FROM lessons AS l
        LEFT JOIN raw_hw AS rh ON rh.lesson_id = l.lesson_id
        INNER JOIN subjects AS s ON s.subject_id = l.subject_id
        INNER JOIN own_groups AS og ON og.group_id = l.group_id
    WHERE s.subject_id NOT IN ({EXCLUDED_IDS}) AND
        date(l.date) BETWEEN
            date('now', '+3 hours', '-1 day') AND
            CASE 
                WHEN strftime('%w', 'now', '+3 hours') IN ('5', '4') THEN date('now', '+3 hours', '+4 days')
                ELSE date('now', '+3 hours', '+2 day')
            END
    """
    async with db.execute(query, (tg_id,)) as cursor:
        return await cursor.fetchall()

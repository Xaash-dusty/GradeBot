from aiosqlite import Connection, Row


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

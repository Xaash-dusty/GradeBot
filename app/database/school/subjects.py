from dataclasses import dataclass

from aiosqlite import Connection, Row

from app.config import EXCLUDED_SUBJECT_IDS

EXCLUDED_IDS: str = EXCLUDED_SUBJECT_IDS or "000"


async def _get_lesson_counts_and_days(db: Connection, subject: str) -> Row:
    query = f"""
    SELECT
        SUM(CASE WHEN l.date < datetime('now', '+3 hours', '-12 hours') THEN 1 ELSE 0 END) AS past_lessons,
        SUM(CASE WHEN l.date > datetime('now', '+3 hours', '-12 hours') THEN 1 ELSE 0 END) AS remaining_lessons,
        MIN(CASE WHEN l.date > datetime('now', '+3 hours', '-12 hours') THEN l.date END) AS next_lesson,
        GROUP_CONCAT(STRFTIME('%w', l.date), ' ') AS days
    FROM lessons AS l
        INNER JOIN subjects AS s ON s.subject_id = l.subject_id
    WHERE PY_LOWER(s.name) = ? AND s.subject_id NOT IN ({EXCLUDED_IDS})
    """

    async with db.execute(query, (subject,)) as cursor:
        return await cursor.fetchone()


async def _get_last_work(db: Connection, tg_id: int, subject: str) -> Row:
    query = f"""
    SELECT l.date, m.value AS mark, wt.weight, wt.title AS work_type, l.title
    FROM marks AS m
        INNER JOIN user_accounts AS ua ON ua.person_id = m.person_id
        INNER JOIN works AS w ON w.work_id = m.work_id
        INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
        INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
        INNER JOIN subjects AS s ON s.subject_id = l.subject_id
    WHERE ua.telegram_id = ? AND PY_LOWER(s.name) = ? AND s.subject_id NOT IN ({EXCLUDED_IDS})
        AND l.date < datetime('now', '+3 hours', '-12 hours')
    ORDER BY l.date DESC
    LIMIT 1
    """

    async with db.execute(query, (tg_id, subject)) as cursor:
        return await cursor.fetchone()


async def _get_grades_stat(db: Connection, tg_id: int, subject: str) -> Row:
    query = f"""
    WITH i AS (SELECT ? AS me)
    SELECT
        COALESCE(SUM(CASE WHEN ua.telegram_id = i.me THEN 1 END), 0) AS my_marks_count,
        GROUP_CONCAT(CASE WHEN ua.telegram_id = i.me THEN m.value END, ' ' ORDER BY l.date, m.mark_id) AS my_marks,
        COALESCE(SUM(CASE WHEN ua.telegram_id = i.me THEN m.value * wt.weight END), 0) AS my_weighted_sum,
        COALESCE(SUM(CASE WHEN ua.telegram_id = i.me THEN wt.weight END), 0) AS my_total_weight,
        SUM(CASE WHEN ua.telegram_id = i.me THEN m.value * wt.weight END) * 1.0
            / SUM(CASE WHEN ua.telegram_id = i.me THEN wt.weight END) AS my_wa,
        COUNT(*) AS class_marks,
        SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) AS class_wa
    FROM marks AS m
        INNER JOIN i
        INNER JOIN works AS w ON w.work_id = m.work_id
        INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
        INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
        INNER JOIN subjects AS s ON s.subject_id = l.subject_id
        LEFT JOIN user_accounts AS ua ON ua.person_id = m.person_id
    WHERE PY_LOWER(s.name) = ? AND s.subject_id NOT IN ({EXCLUDED_IDS})
    """

    async with db.execute(query, (tg_id, subject)) as cursor:
        return await cursor.fetchone()


async def _get_count_works(db: Connection, subject: str) -> Row:
    query = f"""
    SELECT
        SUM(CASE WHEN wt.weight = 2 THEN 1 END) AS idp_works,
        SUM(CASE WHEN wt.weight = 3 THEN 1 END) AS ctl_works
    FROM works AS w
        INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
        INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
        INNER JOIN subjects AS s ON s.subject_id = l.subject_id
    WHERE wt.weight > 1 AND PY_LOWER(s.name) = ? AND l.date < date('now', '+3 hours')
        AND s.subject_id NOT IN ({EXCLUDED_IDS})
    """

    async with db.execute(query, (subject,)) as cursor:
        return await cursor.fetchone()


async def _get_wa_grades_stat(db: Connection, tg_id: int, subject: str) -> Row:
    query = f"""
    WITH personal_wa AS (
        SELECT
            p.name, SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) AS wa_score,
            ua.telegram_id AS tg_id, uan.is_anon,
            ROW_NUMBER() OVER (ORDER BY SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) DESC) AS row_num
        FROM marks AS m
            INNER JOIN works AS w ON w.work_id = m.work_id
            INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
            INNER JOIN persons AS p ON p.person_id = m.person_id
            INNER JOIN lessons AS l ON l.lesson_id = w.lesson_id
            INNER JOIN subjects AS s ON s.subject_id = l.subject_id
            LEFT JOIN user_accounts AS ua ON ua.person_id = m.person_id
            LEFT JOIN user_anon AS uan ON uan.telegram_id = ua.telegram_id
        WHERE PY_LOWER(s.name) = ? AND s.subject_id NOT IN ({EXCLUDED_IDS})
        GROUP BY m.person_id
        ORDER BY wa_score DESC
    ), extreme_wa AS (
        SELECT COUNT(*) AS person_counts,
            MAX(wa_score) AS max_wa, MIN(wa_score) AS min_wa,
            MIN(CASE WHEN tg_id = ? THEN row_num END) AS my_place,
            COALESCE(SUM(CASE WHEN wa_score >= 4.5 THEN 1 END), 0) AS fv_counts,
            COALESCE(SUM(CASE WHEN wa_score >= 3.5 AND wa_score < 4.5 THEN 1 END), 0) AS fr_counts,
            COALESCE(SUM(CASE WHEN wa_score >= 2.5 AND wa_score < 3.5 THEN 1 END), 0) AS th_counts,
            COALESCE(SUM(CASE WHEN wa_score >= 1.5 AND wa_score < 2.5 THEN 1 END), 0) AS tw_counts
        FROM personal_wa
    ), best_user AS (
        SELECT CASE WHEN is_anon THEN 'Аноним' ELSE name END AS best_user_name, wa_score AS best_user_wa
        FROM personal_wa
        WHERE tg_id IS NOT NULL
        ORDER BY wa_score DESC
        LIMIT 1
    )
    SELECT max_wa, min_wa, my_place, best_user_name, best_user_wa,
        person_counts, fv_counts, fr_counts, th_counts, tw_counts
    FROM extreme_wa
    LEFT JOIN best_user ON 1 = 1
    """

    async with db.execute(query, (subject, tg_id)) as cursor:
        return await cursor.fetchone()


async def _get_place_in_top(db: Connection, subject: str) -> Row | None:
    query = f"""
    WITH subjects_top AS (
        SELECT s.name, s.subject_id,
            ROW_NUMBER() OVER (ORDER BY SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) DESC) AS place,
            COUNT(*) OVER () AS subject_counts
        FROM subjects AS s
            INNER JOIN lessons AS l ON l.subject_id = s.subject_id
            INNER JOIN works AS w ON w.lesson_id = l.lesson_id
            INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
            INNER JOIN marks AS m ON m.work_id = w.work_id
        GROUP BY s.subject_id
        HAVING s.subject_id NOT IN ({EXCLUDED_IDS})
    )
    SELECT place, subject_counts
    FROM subjects_top AS st
    WHERE PY_LOWER(st.name) = ? AND st.subject_id NOT IN ({EXCLUDED_IDS})
    """

    async with db.execute(query, (subject,)) as cursor:
        return await cursor.fetchone()


@dataclass(slots=True)
class WaGradesStat:
    person_counts: int
    max_wa: float | None
    min_wa: float | None
    my_place: int | None
    best_user_name: str | None
    best_user_wa: float | None
    fv_counts: int
    fr_counts: int
    th_counts: int
    tw_counts: int


@dataclass(slots=True)
class LastWork:
    mark: int
    weight: int
    title: str | None
    work_type: str
    date: str


@dataclass(slots=True)
class SubjectInfo:
    past_lessons: int
    remaining_lessons: int
    next_lesson: str | None
    schedule: list[str]
    last_work: LastWork | None
    my_marks_count: int
    my_marks: str
    my_weighted_sum: float
    my_total_weight: float
    my_wa: float
    class_marks: int
    class_wa: float
    idp_works: int
    ctl_works: int
    wa_grades: WaGradesStat
    place_in_top: int | None
    subject_counts: int


async def get_subject_info(db: Connection, tg_id: int, subject: str) -> SubjectInfo:
    subject = subject.lower()

    lesson_stat: Row = await _get_lesson_counts_and_days(db=db, subject=subject)
    grades_stat: Row = await _get_grades_stat(db=db, tg_id=tg_id, subject=subject)
    last_work: Row | None = await _get_last_work(db=db, tg_id=tg_id, subject=subject)
    count_works: Row = await _get_count_works(db=db, subject=subject)
    wa_stat: Row = await _get_wa_grades_stat(db=db, tg_id=tg_id, subject=subject)
    place_in_top: Row | None = await _get_place_in_top(db=db, subject=subject)

    raw_days = (
        lesson_stat["days"].split() if lesson_stat and lesson_stat["days"] else []
    )

    return SubjectInfo(
        past_lessons=lesson_stat["past_lessons"] or 0,
        remaining_lessons=lesson_stat["remaining_lessons"] or 0,
        next_lesson=lesson_stat["next_lesson"],
        schedule=sorted(set(raw_days)),
        last_work=LastWork(**last_work) if last_work else None,
        my_marks_count=grades_stat["my_marks_count"] or 0,
        my_marks=grades_stat["my_marks"] or "",
        my_weighted_sum=float(grades_stat["my_weighted_sum"] or 0),
        my_total_weight=float(grades_stat["my_total_weight"] or 0),
        my_wa=float(grades_stat["my_wa"] or 0),
        class_marks=grades_stat["class_marks"] or 0,
        class_wa=float(grades_stat["class_wa"] or 0),
        idp_works=count_works["idp_works"] or 0,
        ctl_works=count_works["ctl_works"] or 0,
        wa_grades=WaGradesStat(**wa_stat),
        place_in_top=place_in_top["place"] if place_in_top else None,
        subject_counts=place_in_top["subject_counts"] if place_in_top else 0,
    )


async def get_subjects_leaderboard(db: Connection) -> list[Row]:
    query = f"""
    SELECT
        s.name AS subject,
        SUM(m.value * wt.weight) * 1.0 / SUM(wt.weight) AS wa_grade,
        COUNT(m.mark_id) AS marks_count
    FROM subjects AS s
        INNER JOIN lessons AS l ON l.subject_id = s.subject_id
        INNER JOIN works AS w ON w.lesson_id = l.lesson_id
        INNER JOIN work_types AS wt ON wt.work_type_id = w.type_id
        INNER JOIN marks AS m ON m.work_id = w.work_id
    GROUP BY s.subject_id, s.name
    HAVING s.subject_id NOT IN ({EXCLUDED_IDS})
    ORDER BY wa_grade DESC, marks_count DESC, s.name ASC
    """

    async with db.execute(query) as cursor:
        return await cursor.fetchall()

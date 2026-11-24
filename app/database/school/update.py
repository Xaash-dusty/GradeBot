from aiosqlite import Connection


async def update_persons(
    db: Connection, persons: list[tuple[int, int, str, str]]
) -> None:
    query = "INSERT OR IGNORE INTO persons (person_id, user_id, name, sex) VALUES (?, ?, ?, ?)"
    await db.executemany(query, persons)
    await db.commit()


async def update_subjects(db: Connection, subjects: list[tuple[int, str]]) -> None:
    query = "INSERT OR IGNORE INTO subjects (subject_id, name) VALUES (?, ?)"
    await db.executemany(query, subjects)
    await db.commit()


async def update_lessons(
    db: Connection, lessons: list[tuple[int, int, str, str]]
) -> None:
    query = """
    INSERT INTO lessons (lesson_id, subject_id, title, date) VALUES (?, ?, ?, ?)
    ON CONFLICT (lesson_id) DO UPDATE SET 
        subject_id = excluded.subject_id,
        title = excluded.title,
        date = excluded.date
    WHERE lessons.title IS NOT excluded.title 
        OR lessons.date IS NOT excluded.date 
        OR lessons.subject_id IS NOT excluded.subject_id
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


async def update_marks(db: Connection, marks: list[tuple[int, int, int, int]]) -> None:
    await db.execute(
        "CREATE TEMP TABLE IF NOT EXISTS temp_mark_ids (mark_id INTEGER PRIMARY KEY)"
    )
    await db.execute("DELETE FROM temp_mark_ids")

    actual_ids = [(m[0],) for m in marks]
    await db.executemany("INSERT INTO temp_mark_ids (mark_id) VALUES (?)", actual_ids)

    await db.execute("""
        DELETE FROM marks 
        WHERE mark_id NOT IN (SELECT mark_id FROM temp_mark_ids)
    """)

    upsert_query = """
    INSERT INTO marks (mark_id, person_id, work_id, value) VALUES (?, ?, ?, ?)
    ON CONFLICT (mark_id) DO UPDATE SET 
        work_id = excluded.work_id,
        value = excluded.value
    WHERE marks.work_id IS NOT excluded.work_id 
        OR marks.value IS NOT excluded.value
    """
    await db.executemany(upsert_query, marks)

    await db.execute("DROP TABLE temp_mark_ids")
    await db.commit()

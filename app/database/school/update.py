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
    WHERE lessons.title != excluded.title 
        OR lessons.date != excluded.date 
        OR lessons.subject_id != excluded.subject_id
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
    WHERE work_types.kind != excluded.kind 
        OR work_types.title != excluded.title 
        OR work_types.weight != excluded.weight
    """
    await db.executemany(query, work_types)
    await db.commit()


async def update_works(db: Connection, works: list[tuple[int, int, int]]) -> None:
    query = """
    INSERT INTO works (work_id, lesson_id, type_id) VALUES (?, ?, ?)
    ON CONFLICT (work_id) DO UPDATE SET 
        lesson_id = excluded.lesson_id,
        type_id = excluded.type_id
    WHERE works.lesson_id != excluded.lesson_id 
        OR works.type_id != excluded.type_id
    """
    await db.executemany(query, works)
    await db.commit()


async def update_marks(db: Connection, marks: list[tuple[int, int, int, int]]) -> None:
    query = """
    INSERT INTO marks (mark_id, person_id, work_id, value) VALUES (?, ?, ?, ?)
    ON CONFLICT (mark_id) DO UPDATE SET 
        work_id = excluded.work_id,
        value = excluded.value
    WHERE marks.work_id != excluded.work_id 
        OR marks.value != excluded.value
    """
    await db.executemany(query, marks)
    await db.commit()

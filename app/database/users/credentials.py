from aiosqlite import Connection


async def get_person_id_by_password(db: Connection, password: str) -> int | None:
    async with db.execute(
        "SELECT person_id FROM person_passwords WHERE password = ?", (password,)
    ) as cursor:
        row = await cursor.fetchone()

    return row["person_id"] if row is not None else None


async def get_password_by_person_id(db: Connection, person_id: int) -> str | None:
    async with db.execute(
        "SELECT password FROM person_passwords WHERE person_id = ?", (person_id,)
    ) as cursor:
        row = await cursor.fetchone()

    return row["password"] if row is not None else None
